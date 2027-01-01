from __future__ import annotations

from ..model.occupancy import Occupancy


class CurrentOccupancy:
    def __init__(self, signals):
        self.signals = signals

    async def execute(self, showtime_id: str) -> Occupancy:
        return await self.signals.occupancy(showtime_id) or Occupancy()
