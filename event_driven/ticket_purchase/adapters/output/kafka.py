from __future__ import annotations

from common.events import EventsInKafka, envelope
from common.kafka import NewTopic, admin, producer

SOURCE = "ticket-purchase-msrv"


async def create_topic() -> None:
    # [book:62]
    # [book:106]
    await admin.create_topics([NewTopic("ticket-purchase.outbound", num_partitions=4, replication_factor=3)])
    # [so:62]
    # [/so]
    # [/book:106]
    # [/book:62]


def purchase_events() -> EventsInKafka:
    return EventsInKafka(producer, "ticket-purchase.outbound", SOURCE)


async def publish_and_see_to_partition(event, correlation=None):
    # [book:107]
    write = await producer.send_and_wait("ticket-purchase.outbound", key=event.purchase_id,
                                            value=envelope(event, SOURCE, correlation))
    # [/book:107]
    return write
