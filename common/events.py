from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

KEYS = ("purchase_id", "payment_id", "showtime_id", "movie_id")


# [book:120]
def key(event) -> str:
    return next(str(getattr(event, c)) for c in KEYS if hasattr(event, c))
# [/book:120]


def envelope(event, source: str, correlation: str | None = None) -> dict:
    return {
        "specversion": "1.0", "kind": event.kind, "type": event.type, "id": str(uuid4()),
        "source": source, "time": datetime.now(timezone.utc).isoformat(),
        "correlationid": correlation or key(event), "datacontenttype": "application/json", "data": event.payload(),
    }


class EventsInKafka:
    def __init__(self, producer, topic: str, source: str):
        self.producer, self.topic, self.source = producer, topic, source

    # [book:events_in_kafka]
    # [book:120]
    async def publish(self, event, correlation: str | None = None) -> None:
        await self.producer.send_and_wait(self.topic, key=key(event),
                                          value=envelope(event, self.source, correlation))
    # [/book:120]
    # [/book:events_in_kafka]


class EventsInChannel:
    def __init__(self, publish, channel: str, source: str):
        self.publish_in_channel, self.channel, self.source = publish, channel, source

    async def publish(self, event, correlation: str | None = None) -> None:
        await self.publish_in_channel(self.channel, envelope(event, self.source, correlation), key=key(event))


class WithoutPublication:
    async def publish(self, event, correlation: str | None = None) -> None:
        return None
