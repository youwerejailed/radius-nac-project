from sqlalchemy import Column, Integer, String, BigInteger, DateTime, Text
from database import Base

class RadCheck(Base):
    __tablename__ = "radcheck"
    id        = Column(Integer, primary_key=True, index=True)
    username  = Column(String(64), index=True)
    attribute = Column(String(64))
    op        = Column(String(2))
    value     = Column(String(253))

class RadReply(Base):
    __tablename__ = "radreply"
    id        = Column(Integer, primary_key=True)
    username  = Column(String(64), index=True)
    attribute = Column(String(64))
    op        = Column(String(2))
    value     = Column(String(253))

class RadUserGroup(Base):
    __tablename__ = "radusergroup"
    id        = Column(Integer, primary_key=True)
    username  = Column(String(64), index=True)
    groupname = Column(String(64))
    priority  = Column(Integer)

class RadGroupReply(Base):
    __tablename__ = "radgroupreply"
    id        = Column(Integer, primary_key=True)
    groupname = Column(String(64), index=True)
    attribute = Column(String(64))
    op        = Column(String(2))
    value     = Column(String(253))

class RadAcct(Base):
    __tablename__ = "radacct"
    radacctid          = Column(BigInteger, primary_key=True)
    acctsessionid      = Column(String(64))
    acctuniqueid       = Column(String(32))
    username           = Column(String(64), index=True)
    nasipaddress       = Column(String(15))
    nasportid          = Column(String(15))
    acctstarttime      = Column(DateTime(timezone=True))
    acctupdatetime     = Column(DateTime(timezone=True))
    acctstoptime       = Column(DateTime(timezone=True))
    acctinputoctets    = Column(BigInteger, default=0)
    acctoutputoctets   = Column(BigInteger, default=0)
    calledstationid    = Column(String(50))
    callingstationid   = Column(String(50))
    acctterminatecause = Column(String(32))
    servicetype        = Column(String(32))
    framedipaddress    = Column(String(15))
