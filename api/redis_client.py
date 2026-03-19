import os
import redis.asyncio as aioredis

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))

redis_client = aioredis.Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    decode_responses=True
)

RATE_LIMIT_MAX     = 5    # max başarısız deneme
RATE_LIMIT_WINDOW  = 300  # 5 dakika (saniye)
SESSION_TTL        = 3600 # 1 saat

async def check_rate_limit(username: str) -> bool:
    """True = engellenmiş"""
    key = f"ratelimit:{username}"
    count = await redis_client.get(key)
    return int(count) >= RATE_LIMIT_MAX if count else False

async def increment_fail(username: str):
    key = f"ratelimit:{username}"
    pipe = redis_client.pipeline()
    await pipe.incr(key)
    await pipe.expire(key, RATE_LIMIT_WINDOW)
    await pipe.execute()

async def reset_fail(username: str):
    await redis_client.delete(f"ratelimit:{username}")

async def set_active_session(username: str, session_data: dict):
    key = f"session:{username}"
    await redis_client.hset(key, mapping=session_data)
    await redis_client.expire(key, SESSION_TTL)

async def get_active_session(username: str):
    key = f"session:{username}"
    return await redis_client.hgetall(key)

async def delete_session(username: str):
    await redis_client.delete(f"session:{username}")

async def get_all_sessions() -> list:
    keys = await redis_client.keys("session:*")
    sessions = []
    for key in keys:
        data = await redis_client.hgetall(key)
        if data:
            sessions.append(data)
    return sessions
