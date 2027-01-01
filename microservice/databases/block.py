from __future__ import annotations

try:
    from redis.asyncio import Redis
except ImportError:
    Redis = None

SECOND_BLOCK = 600


# [book:db_block]
async def block(redis: Redis, showtime_id: str, seat: str, purchase_id: str) -> bool:
    return bool(await redis.set(f"block:{showtime_id}:{seat}", purchase_id, nx=True, ex=SECOND_BLOCK))


async def release(redis: Redis, showtime_id: str, seat: str) -> None:
    await redis.delete(f"block:{showtime_id}:{seat}")
# [/book:db_block]
