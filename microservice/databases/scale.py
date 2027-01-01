from __future__ import annotations

import asyncio
import bisect
import hashlib
import time


# [book:db_replicas]
class Connections:
    def __init__(self, primary, replicas, second_window: float = 5.0):
        self.primary, self.replicas, self.window = primary, replicas, second_window
        self.last_write: dict[str, float] = {}

    def for_write(self, customer_id: str):
        self.last_write[customer_id] = time.monotonic()
        return self.primary

    def for_read(self, customer_id: str):
        if time.monotonic() - self.last_write.get(customer_id, 0) < self.window:
            return self.primary
        return self.replicas[hash(customer_id) % len(self.replicas)]
# [/book:db_replicas]


# [book:db_shard]
def shard_showtime(showtime_id: str, shards: list) -> object:
    h = int(hashlib.sha256(showtime_id.encode()).hexdigest(), 16)
    return shards[h % len(shards)]
# [/book:db_shard]


# [book:db_multi_primary]
CINEMA_REGION = {"paulista": "southeast", "good-trip": "northeast", "mills": "south"}


class MultiPrimary:
    def __init__(self, primary: dict[str, object], local_region: str):
        self.primary, self.local_region = primary, local_region

    def for_write(self, cinema: str):
        return self.primary[CINEMA_REGION[cinema]]

    def for_read(self):
        return self.primary[self.local_region]
# [/book:db_multi_primary]


class QuorumNotReached(Exception):
    pass


# [book:db_leaderless]
class Quorum:
    def __init__(self, replicas: list, w: int = 2, r: int = 2):
        self.replicas, self.w, self.r = replicas, w, r

    async def write(self, key: str, amount: dict) -> None:
        version = time.time_ns()
        done = await asyncio.gather(*(rep.write(key, amount, version) for rep in self.replicas),
                                      return_exceptions=True)
        if sum(not isinstance(f, Exception) for f in done) < self.w:
            raise QuorumNotReached(key)

    async def read(self, key: str) -> dict:
        read = await asyncio.gather(*(rep.read(key) for rep in self.replicas), return_exceptions=True)
        valid = [l for l in read if not isinstance(l, Exception)]
        if len(valid) < self.r:
            raise QuorumNotReached(key)
        return max(valid, key=lambda l: l["version"])["amount"]
# [/book:db_leaderless]


def _hash(text: str) -> int:
    return int(hashlib.sha256(text.encode()).hexdigest()[:16], 16)


# [book:db_hash_consistente]
class RingShards:
    def __init__(self, shards: list[str], points_by_shard: int = 100):
        self.ring = sorted((_hash(f"{s}#{i}"), s) for s in shards for i in range(points_by_shard))
        self.positions = [p for p, _ in self.ring]

    def shard_showtime(self, showtime_id: str) -> str:
        i = bisect.bisect(self.positions, _hash(showtime_id)) % len(self.ring)
        return self.ring[i][1]
# [/book:db_hash_consistente]
