from __future__ import annotations

import bisect
import hashlib
import itertools
from collections import defaultdict

from common.web import http


# [book:availability_based]
class ByAvailability:
    def __init__(self, main: list[str], health, reservations: list[str] = ()):
        self.main, self.reservations, self.health = main, list(reservations), health

    def available(self) -> list[str]:
        ready = [i for i in self.main if self.health.ready(i)]
        return ready or [i for i in self.reservations if self.health.ready(i)]
# [/book:availability_based]


# [book:load_based]
class ByLoad:
    def __init__(self, availability: "ByAvailability"):
        self.availability = availability
        self.in_progress = defaultdict(int)

    def choose(self) -> str:
        return min(self.availability.available(), key=lambda i: self.in_progress[i])

    async def forward(self, request):
        instance = self.choose()
        self.in_progress[instance] += 1
        try:
            return await http.send(instance, request)
        finally:
            self.in_progress[instance] -= 1
# [/book:load_based]


# [book:weighted_round_robin]
class ByWeight:
    def __init__(self, weights: dict[str, int]):
        self.weights = weights
        self.round = itertools.cycle(self._build())

    def _build(self) -> list[str]:
        return [i for i, weight in self.weights.items() for _ in range(weight)]

    def choose(self) -> str:
        return next(self.round)

    def adjust(self, instance: str, weight: int) -> None:
        self.weights[instance] = weight
        self.round = itertools.cycle(self._build())
# [/book:weighted_round_robin]


# [book:consistent_hashing]
class HashRing:
    def __init__(self, instances: list[str], points_by_instance: int = 100):
        self.ring = sorted((self._hash(f"{i}#{p}"), i)
                           for i in instances for p in range(points_by_instance))

    @staticmethod
    def _hash(amount: str) -> int:
        return int.from_bytes(hashlib.sha256(amount.encode()).digest()[:8], "big")

    def choose(self, key: str) -> str:
        position = bisect.bisect(self.ring, (self._hash(key), ""))
        return self.ring[position % len(self.ring)][1]

# [/book:consistent_hashing]
