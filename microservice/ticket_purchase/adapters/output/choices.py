from __future__ import annotations

import json


# [book:horizontal_scaling]
class ChoicesInRedis:
    def __init__(self, redis, expires_at: int = 600):
        self.redis, self.expires_at = redis, expires_at

    async def store(self, purchase_id: str, seats: list[str]) -> None:
        await self.redis.set(f"choice:{purchase_id}", json.dumps(seats), ex=self.expires_at)

    async def fetch(self, purchase_id: str) -> list[str]:
        amount = await self.redis.get(f"choice:{purchase_id}")
        return json.loads(amount) if amount else []
# [/book:horizontal_scaling]
