from __future__ import annotations

import json
from datetime import datetime

from common.eventstore import payload, eventstore
from common.kafka import KAFKA, AIOKafkaConsumer, NewTopic, TopicPartition, admin, consumer, producer
from common.rabbitmq_stream import (RABBIT, AMQPMessage, ConsumerOffsetSpecification, MessageContext, OffsetType,
                                   SuperStreamConsumer, amqp_decoder)

try:
    from aio_pika import Message
except ImportError:
    Message = None


# [book:start_stream]
async def reprocess_since(analytics, instant: datetime):
    c = AIOKafkaConsumer(group_id="analytics-reprocess", enable_auto_commit=False,
                         value_deserializer=json.loads, **KAFKA)
    await c.start()
    partitions = [TopicPartition("ticket-purchase.outbound", p) for p in range(4)]
    c.assign(partitions)
    positions = await c.offsets_for_times({tp: int(instant.timestamp() * 1000) for tp in partitions})
    for tp, pos in positions.items():
        if pos: c.seek(tp, pos.offset)
        else: await c.seek_to_end(tp)
    async for msg in c:
        await analytics.record(msg.value)
# [/book:start_stream]


# [book:start_stream_rabbit]
async def reprocess_since_rabbit(analytics, instant: datetime):
    async def receive(msg: AMQPMessage, context: MessageContext):
        await analytics.record(json.loads(msg.body))

    consumer = SuperStreamConsumer(**RABBIT, super_stream="ticket-purchase.outbound")
    await consumer.start()
    await consumer.subscribe(callback=receive, decoder=amqp_decoder,
                               offset_specification=ConsumerOffsetSpecification(
                                   OffsetType.TIMESTAMP, int(instant.timestamp() * 1000)))
    await consumer.run()
# [/book:start_stream_rabbit]


# [book:start_stream_esdb]
async def reprocess_since_esdb(analytics, instant: datetime):
    async for event in await eventstore.subscribe_to_all(filter_include=[r"purchase-.*"], filter_by_stream_name=True):
        if event.recorded_at < instant:
            continue
        await analytics.record(payload(event))
# [/book:start_stream_esdb]


# [book:stream_retencao]
async def create_topics():
    await admin.create_topics([
        NewTopic("ticket-purchase.outbound", num_partitions=4, replication_factor=3,
                 topic_configs={"retention.ms": str(7 * 24 * 60 * 60 * 1000)}),
        NewTopic("movie-management.outbound", num_partitions=4, replication_factor=3,
                 topic_configs={"cleanup.policy": "compact"}),
    ])


async def publish_showtime(showtime: dict):
    await producer.send_and_wait("movie-management.outbound", key=showtime["showtimeId"], value=showtime)
# [/book:stream_retencao]


# [book:stream_retencao_esdb]
async def hold_cart(cart_id: str):
    await eventstore.set_stream_metadata(f"cart-{cart_id}",
                                         metadata={"$maxAge": 7 * 24 * 60 * 60})
# [/book:stream_retencao_esdb]


# [book:stream_lag]
async def lag(c: AIOKafkaConsumer) -> dict[int, int]:
    partitions = list(c.assignment())
    end = await c.end_offsets(partitions)
    return {tp.partition: end[tp] - (await c.committed(tp) or 0) for tp in partitions}
# [/book:stream_lag]


# [book:stream_lag_esdb]
async def delay(group: str = "ticket-issuance", origin: str = "$ce-purchase") -> dict:
    info = await eventstore.get_subscription_info(group, origin)
    return {"confirmed": info.last_checkpointed_event_position,
            "written": info.last_known_event_position,
            "in_wait": info.live_buffer_count + info.read_buffer_count,
            "parked": info.parked_message_count}
# [/book:stream_lag_esdb]


# [book:filter_stream]
async def publish(channel, event: dict):
    await channel.default_exchange.publish(
        Message(json.dumps(event).encode(), headers={"x-filter-stream-value": event["type"]}),
        routing_key="ticket-purchase.outbound")


async def consume_confirmed(channel, process):
    await channel.set_qos(prefetch_count=100)
    stream = await channel.declare_queue("ticket-purchase.outbound", durable=True, arguments={"x-queue-type": "stream"})
    async with stream.iterator(arguments={"x-filter-stream": "PurchaseConfirmed", "x-stream-offset": "first"}) as msgs:
        async for m in msgs:
            if m.headers.get("x-filter-stream-value") == "PurchaseConfirmed":
                await process(json.loads(m.body))
            await m.ack()
# [/book:filter_stream]


# [book:stream_as_queue_topic]
def as_queue():
    instance_1 = consumer("ticket-purchase.outbound", group="ticket-issuance")
    instance_2 = consumer("ticket-purchase.outbound", group="ticket-issuance")
    return instance_1, instance_2


def as_topic():
    issuance = consumer("ticket-purchase.outbound", group="ticket-issuance")
    my_tickets = consumer("ticket-purchase.outbound", group="my-tickets")
    return issuance, my_tickets


def rereading():
    return consumer("ticket-purchase.outbound", group="sales-per-showtime", since_start=True)
# [/book:stream_as_queue_topic]
