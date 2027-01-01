from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid5

from common.eventstore import StreamState, new_event
from common.kafka import consumer

try:
    from pymongo.errors import DuplicateKeyError
except ImportError:
    DuplicateKeyError = Exception

NAMESPACE = UUID("6f1c2a3e-2b7d-4c1a-9e55-3f0a8d1b2c44")


# [book:96]
async def sink_with_event_store(eventstore):
    async for msg in consumer("showtime-occupancy.inbound", group="ticket-sink-store", since_start=True, avro=True):
        ticket_id = int.from_bytes(msg.key, "big")
        event = msg.value
        await eventstore.append_to_stream(f"ticket-{ticket_id}", current_version=StreamState.ANY,
            events=new_event(event["type"], event,
                               id=uuid5(NAMESPACE, f"{msg.topic}-{msg.partition}-{msg.offset}")))
# [/book:96]


# [book:97]
async def sink_with_database(mongo):
    events = mongo.cinema.ticket_event
    async for msg in consumer("showtime-occupancy.inbound", group="ticket-sink", since_start=True, avro=True):
        event = msg.value
        await events.replace_one(
            {"_id": f"{msg.topic}-{msg.partition}-{msg.offset}"},
            {"ticketId": int.from_bytes(msg.key, "big"),
             **event, "receivedAt": datetime.now(timezone.utc)},
            upsert=True)
# [/book:97]


# [book:new_single_writer]
FIELDS = {"PurchaseConfirmed": ("purchase", ["customerId", "showtimeId", "seats"]),
          "TicketsIssued": ("issuance", ["tickets"])}


async def single_writer(ticket_view):
    async for msg in consumer(["ticket-view.inbound"], group="ticket-view-sink"):
        e = msg.value
        if e["type"] not in FIELDS:
            continue
        source, fields = FIELDS[e["type"]]
        d, version = e["data"], msg.offset
        try:
            await ticket_view.update_one(
                {"_id": d["purchaseId"], f"version.{source}": {"$not": {"$gte": version}}},
                {"$set": {**{c: d[c] for c in fields}, f"version.{source}": version}},
                upsert=True)
        except DuplicateKeyError:
            pass
# [/book:new_single_writer]
