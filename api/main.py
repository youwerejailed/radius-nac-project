from fastapi import FastAPI, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone
import hashlib

from database import get_db
from models import RadCheck, RadReply, RadUserGroup, RadGroupReply, RadAcct
from redis_client import (
    check_rate_limit, increment_fail, reset_fail,
    set_active_session, get_active_session,
    delete_session, get_all_sessions
)

app = FastAPI(title="RADIUS Policy Engine", version="1.0.0")


# ---------- Pydantic Schemas ----------

class AuthRequest(BaseModel):
    username: str
    password: str

class AuthorizeRequest(BaseModel):
    username: str

class AccountingRequest(BaseModel):
    username:         str
    session_id:       str
    unique_id:        str
    nas_ip:           str
    status_type:      str
    input_octets:     Optional[str] = "0"
    output_octets:    Optional[str] = "0"
    session_time:     Optional[str] = "0"
    framed_ip:        Optional[str] = ""
    called_station:   Optional[str] = ""
    calling_station:  Optional[str] = ""
    terminate_cause:  Optional[str] = ""

# ---------- Yardımcı Fonksiyonlar ----------

def verify_password(plain: str, stored: str, attribute: str) -> bool:
    if attribute == "Cleartext-Password":
        return plain == stored
    elif attribute == "MD5-Password":
        return hashlib.md5(plain.encode()).hexdigest() == stored
    return False

# ---------- Endpoints ----------

@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/accounting-debug")
async def accounting_debug(request: Request):
    body = await request.json()
    print("ACCOUNTING DEBUG:", body)
    return {"received": body}


@app.post("/auth")
async def authenticate(req: AuthRequest, db: AsyncSession = Depends(get_db)):
    """PAP/CHAP kimlik dogrulama + rate-limit kontrolu"""

    if await check_rate_limit(req.username):
        raise HTTPException(status_code=429, detail="Too many failed attempts")

    result = await db.execute(
        select(RadCheck).where(
            and_(
                RadCheck.username == req.username,
                RadCheck.attribute.in_(["Cleartext-Password", "MD5-Password"])
            )
        )
    )
    user = result.scalars().first()

    if not user:
        await increment_fail(req.username)
        raise HTTPException(status_code=401, detail="User not found")

    if not verify_password(req.password, user.value, user.attribute):
        await increment_fail(req.username)
        raise HTTPException(status_code=401, detail="Invalid credentials")

    await reset_fail(req.username)

    return {"result": "Access-Accept", "username": req.username}


@app.post("/authorize")
async def authorize(req: AuthorizeRequest, db: AsyncSession = Depends(get_db)):
    """Kullanicinin grubuna gore VLAN atributlerini doner"""

    grp_result = await db.execute(
        select(RadUserGroup).where(RadUserGroup.username == req.username)
    )
    user_group = grp_result.scalars().first()

    if not user_group:
        return {
            "result": "Access-Accept",
            "attributes": {
                "Tunnel-Type": "13",
                "Tunnel-Medium-Type": "6",
                "Tunnel-Private-Group-Id": "30"
            }
        }

    attrs_result = await db.execute(
        select(RadGroupReply).where(RadGroupReply.groupname == user_group.groupname)
    )
    attrs = attrs_result.scalars().all()
    attributes = {a.attribute: a.value for a in attrs}

    return {
        "result": "Access-Accept",
        "group": user_group.groupname,
        "attributes": attributes
    }


@app.post("/accounting")
async def accounting(req: AccountingRequest, db: AsyncSession = Depends(get_db)):
    """Accounting-Start / Interim-Update / Stop islemleri"""

    now = datetime.now(timezone.utc)

    if req.status_type == "Start":
        acct = RadAcct(
            acctsessionid    = req.session_id or "",
            acctuniqueid     = req.unique_id or "",
            username         = req.username,
            nasipaddress     = req.nas_ip or "",
            nasportid        = None,
            acctstarttime    = now,
            acctupdatetime   = now,
            acctinputoctets  = int(req.input_octets or 0),
            acctoutputoctets = int(req.output_octets or 0),
            calledstationid  = req.called_station or "",
            callingstationid = req.calling_station or "",
            framedipaddress  = req.framed_ip or "",
            acctterminatecause = "",
            servicetype      = None,
        )
        db.add(acct)
        await db.commit()

        await set_active_session(req.username, {
            "username":   req.username,
            "session_id": req.session_id,
            "nas_ip":     req.nas_ip or "",
            "start_time": now.isoformat(),
            "framed_ip":  req.framed_ip or ""
        })

    elif req.status_type == "Interim-Update":
        result = await db.execute(
            select(RadAcct).where(RadAcct.acctsessionid == req.session_id)
        )
        acct = result.scalars().first()
        if acct:
            acct.acctupdatetime   = now
            acct.acctinputoctets  = int(req.input_octets or 0)
            acct.acctoutputoctets = int(req.output_octets or 0)
            await db.commit()

    elif req.status_type == "Stop":
        result = await db.execute(
            select(RadAcct).where(RadAcct.acctsessionid == req.session_id)
        )
        acct = result.scalars().first()
        if acct:
            acct.acctstoptime        = now
            acct.acctupdatetime      = now
            acct.acctinputoctets     = int(req.input_octets or 0)
            acct.acctoutputoctets    = int(req.output_octets or 0)
            acct.acctterminatecause  = req.terminate_cause or ""
            await db.commit()

        await delete_session(req.username)

    return {"result": "ok", "status_type": req.status_type}


@app.get("/users")
async def list_users(db: AsyncSession = Depends(get_db)):
    """Tum kullanicilari ve gruplarini listele"""
    result = await db.execute(
        select(RadCheck).where(
            RadCheck.attribute.in_(["Cleartext-Password", "MD5-Password"])
        )
    )
    users = result.scalars().all()

    user_list = []
    for u in users:
        grp = await db.execute(
            select(RadUserGroup).where(RadUserGroup.username == u.username)
        )
        group = grp.scalars().first()
        user_list.append({
            "username":  u.username,
            "group":     group.groupname if group else "none",
            "attribute": u.attribute
        })

    return {"users": user_list}


@app.get("/sessions/active")
async def active_sessions():
    """Redis'teki aktif oturumlari doner"""
    sessions = await get_all_sessions()
    return {"count": len(sessions), "sessions": sessions}
