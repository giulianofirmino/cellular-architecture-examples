from __future__ import annotations

from typing import Protocol

from our_cinema.common.model import BusinessRule
from our_cinema.common.ports import Events, Repository

from ..model import IssuanceRejected, Ticket, IssuanceMap


class Maps(Repository[IssuanceMap], Protocol):
    async def purchase(self, purchase_id: str) -> IssuanceMap | None: ...


# [book:issue_tickets]
class IssueTickets:
    # [omit]
    def __init__(self, maps: Maps, events: Events):
        self.maps, self.events = maps, events

    # [/omit]
    async def execute(self, purchase_id: str, showtime_id: str, seats: list[str],
                       correlation: str | None = None) -> list[str]:
        map = await self.maps.por_id(showtime_id) or IssuanceMap(id=showtime_id)
        try:
            event = map.issue(purchase_id, seats)
        except BusinessRule as refusal:
            await self.events.publish(IssuanceRejected(purchase_id, refusal.code, str(refusal)), correlation)
            return []
        await self.maps.save(map)
        map.withdraw_events()
        await self.events.publish(event, correlation)
        return event.tickets
# [/book:issue_tickets]


class CancelTickets:
    def __init__(self, maps: Maps, events: Events):
        self.maps, self.events = maps, events

    async def execute(self, purchase_id: str, correlation: str | None = None) -> int:
        map = await self.maps.purchase(purchase_id)
        if map is None:
            return 0
        canceled = map.cancel_purchase(purchase_id)
        await self.maps.save(map)
        map.withdraw_events()
        for event in canceled:
            await self.events.publish(event, correlation)
        return len(canceled)


class GetTickets:
    def __init__(self, maps: Maps):
        self.maps = maps

    async def execute(self, purchase_id: str) -> list[Ticket]:
        map = await self.maps.purchase(purchase_id)
        return map.purchase(purchase_id) if map else []
