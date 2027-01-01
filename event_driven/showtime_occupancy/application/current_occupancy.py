from __future__ import annotations

from typing import Protocol

from ..model.occupancy import Occupancy, reduce

INTERVAL_SNAPSHOT = 100


class ShowtimeEvents(Protocol):
    async def last_snapshot(self, showtime_id: str) -> tuple[Occupancy, int] | None: ...
    async def since(self, showtime_id: str, review: int) -> list[tuple[str, dict, int]]: ...
    async def write_snapshot(self, showtime_id: str, occupancy: Occupancy, review: int) -> None: ...


class CurrentOccupancy:
    def __init__(self, showtimes: ShowtimeEvents):
        self.showtimes = showtimes

    # [book:91]
    async def execute(self, showtime_id: str) -> Occupancy:
        snapshot = await self.showtimes.last_snapshot(showtime_id)
        occupancy, review = snapshot or (Occupancy(), -1)
        start = review
        for type, data, position in await self.showtimes.since(showtime_id, review):
            occupancy, review = reduce(occupancy, type, data), position
        if review - start >= INTERVAL_SNAPSHOT:
            await self.showtimes.write_snapshot(showtime_id, occupancy, review)
        return occupancy
    # [/book:91]
