from __future__ import annotations

import math
import time

from common.web import app, json, response


# [book:rate_limiting]
class TokenBucket:
    def __init__(self, redis, rate: float, max: int):
        self.redis, self.rate, self.max = redis, rate, max

    async def allow(self, customer: str) -> tuple[bool, float]:
        now = time.time()
        sheets, last = await self.redis.hmget(f"bucket:{customer}", "sheets", "last")
        sheets = float(sheets) if sheets else self.max
        sheets = min(self.max, sheets + (now - float(last or now)) * self.rate)
        allowed = sheets >= 1
        await self.redis.hset(f"bucket:{customer}", mapping={"sheets": sheets - allowed, "last": now})
        return allowed, 0 if allowed else (1 - sheets) / self.rate
# [/book:rate_limiting]


def routes(redis, showtime_map, capacity_use):
    # [book:rate_limiting]
    limit = TokenBucket(redis, rate=5, max=10)

    @app.get("/showtimes/{id}/map")
    async def map(req):
        if capacity_use() > 0.8:
            return response(503, headers={"Retry-After": "2"})
        allowed, wait = await limit.allow(req.customer_id)
        if not allowed:
            return response(429, headers={"Retry-After": str(math.ceil(wait))})
        return json(await showtime_map.execute(req.params["id"]))
    # [/book:rate_limiting]
