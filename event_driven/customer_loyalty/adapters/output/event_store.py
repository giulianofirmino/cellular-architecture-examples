from __future__ import annotations

from datetime import datetime, timezone

from common.eventstore import NotFoundError, StreamState, payload, new_event


class CustomerEventsInEventStore:
    def __init__(self, eventstore):
        self.eventstore = eventstore

    # [book:event_reduction]
    async def last_snapshot(self, customer_id):
        try:
            for event in await self.eventstore.get_stream(f"customer-{customer_id}-balance", backwards=True, limit=1):
                d = payload(event)
                return d["balance"], d["review"]
        except NotFoundError:
            pass
        return None

    async def since(self, customer_id, review):
        start = None if review < 0 else review + 1
        try:
            events = await self.eventstore.get_stream(f"customer-{customer_id}", stream_position=start)
        except NotFoundError:
            return []
        return [(e.type, payload(e), e.stream_position) for e in events]

    async def write_snapshot(self, customer_id, balance, review):
        await self.eventstore.append_to_stream(f"customer-{customer_id}-balance", current_version=StreamState.ANY,
            events=new_event("BalanceCalculated", {"customerId": customer_id, "balance": balance,
                                                  "review": review,
                                                  "calculatedAt": datetime.now(timezone.utc).isoformat()}))
    # [/book:event_reduction]


class BalancesInMongo:
    def __init__(self, collection):
        self.collection = collection

    async def write(self, customer_id: str, balance: int) -> None:
        await self.collection.update_one({"_id": customer_id}, {"$set": {"balance": balance}}, upsert=True)
