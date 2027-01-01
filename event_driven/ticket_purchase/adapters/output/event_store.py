from __future__ import annotations

from datetime import datetime, timezone

from common.eventstore import NotFoundError, StreamState, WrongCurrentVersion, payload, new_event
from common.kafka import producer
from our_cinema.common.model import Money
from our_cinema.common.ports import VersionConflict
from our_cinema.ticket_purchase.model import Purchase, PurchaseItem, Status, TicketType

INTERVAL_SNAPSHOT = 50
PROJECTION_VERSION = 3


class PurchasesInEventStore:
    def __init__(self, eventstore):
        self.eventstore = eventstore

    # [book:60]
    # [book:63]
    # [book:74]
    # [book:102]
    async def save(self, purchase: Purchase) -> None:
        events = [new_event(e.type, e.payload()) for e in purchase.pending_events]
        # [sem:63]
        # [/sem]
        expected = StreamState.IN_STREAM if purchase.version == 0 else purchase.version - 1
        try:
            await self.eventstore.append_to_stream(f"purchase-{purchase.id}", current_version=expected, events=events)
        except WrongCurrentVersion:
            raise VersionConflict(purchase.id)
        purchase.version += len(events)
        # [so:63]
        # [/so]
    # [/book:102]
    # [/book:74]
    # [/book:63]
    # [/book:60]

    # [book:61]
    # [book:75]
    # [book:100]
    async def por_id(self, purchase_id: str) -> Purchase | None:
        # [omit@61,75: in long streams, it starts from the last snapshot]
        snapshot = await self.last_snapshot(purchase_id)
        purchase = self._state(snapshot["state"], snapshot["review"]) if snapshot else None
        start = snapshot["review"] if snapshot else -1
        # [/omit]
        events, review = [], start
        try:
            for event in await self.eventstore.get_stream(f"purchase-{purchase_id}",
                                                           stream_position=start + 1 if snapshot else None):
                events.append((event.type, payload(event)))
                review = event.stream_position
        except NotFoundError:
            return purchase
        for type, d in events:
            purchase = Purchase.apply(purchase, type, d)
        # [omit@61,75]
        if review - start >= INTERVAL_SNAPSHOT:
            await self.eventstore.append_to_stream(f"purchase-{purchase_id}-snapshot", current_version=StreamState.ANY,
                events=new_event("PurchaseSnapshot", {"state": self._for_state(purchase), "review": review,
                                                      "projectionVersion": PROJECTION_VERSION,
                                                      "createdAt": datetime.now(timezone.utc).isoformat()}))
        # [/omit]
        return purchase

    async def last_snapshot(self, purchase_id: str) -> dict | None:
        try:
            for event in await self.eventstore.get_stream(f"purchase-{purchase_id}-snapshot", backwards=True, limit=1):
                snapshot = payload(event)
                if snapshot["projectionVersion"] == PROJECTION_VERSION:
                    return snapshot
        except NotFoundError:
            pass
        return None
    # [/book:100]
    # [/book:75]
    # [/book:61]

    # [book:101]
    async def limit_snapshots(self, purchase_id: str) -> None:
        await self.eventstore.set_stream_metadata(f"purchase-{purchase_id}-snapshot", metadata={"$maxCount": 3})
    # [/book:101]

    @staticmethod
    def _for_state(c: Purchase) -> dict:
        return {"id": c.id, "customerId": c.customer_id, "showtimeId": c.showtime_id, "cpf": c.cpf,
                "status": c.status.value,
                "items": [{"seat": i.seat, "type": i.type.value, "amount": i.amount.cents} for i in c.items]}

    @staticmethod
    def _state(d: dict, review: int) -> Purchase:
        return Purchase(id=d["id"], customer_id=d["customerId"], showtime_id=d["showtimeId"], cpf=d["cpf"],
                      status=Status(d["status"]), version=review + 1,
                      items=[PurchaseItem(Money(i["amount"]), i["seat"], TicketType(i["type"])) for i in d["items"]])


class PublisherEventStore:
    def __init__(self, eventstore, checkpoints):
        self.eventstore, self.checkpoints = eventstore, checkpoints

    # [book:76]
    async def execute(self):
        async for event in await self.eventstore.subscribe_to_all(
                commit_position=await self.checkpoints.read("purchase-publisher"),
                filter_include=[r"purchase-\d.*"], filter_by_stream_name=True):
            data = payload(event)
            await producer.send_and_wait("ticket-purchase.outbound", key=data["purchaseId"],
                                         value={"type": event.type, "id": str(event.id), "data": data})
            await self.checkpoints.save("purchase-publisher", event.commit_position)
    # [/book:76]
