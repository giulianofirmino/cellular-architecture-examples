from __future__ import annotations

import asyncio

from common.kafka import KAFKA, AcknowledgeType, ShareConsumer, consumer, shared_consumer
from common.web import json_dumps, json_loads

try:
    from aio_pika import DeliveryMode, Message
except ImportError:
    DeliveryMode = Message = None

from our_cinema.ticket_issuance.application.choreography import StoreReservation
from ..output.showtimes import ShowtimeCopy


class PurchaseQueue:
    def __init__(self, channel, store: StoreReservation):
        self.channel, self.store = channel, store

    # [book:new_queue]
    async def execute(self):
        queue = await self.channel.declare_queue("ticket-purchase.outbound", durable=True)
        async with queue.iterator() as messages:
            async for m in messages:
                async with m.process():
                    e = json_loads(m.body)
                    await self.store.execute(e["data"]["purchaseId"], e["data"]["showtimeId"], e["data"]["seats"])
    # [/book:new_queue]


class IdempotentPurchaseQueue:
    def __init__(self, channel, store: StoreReservation, processed):
        self.channel, self.store, self.processed = channel, store, processed

    # [book:idempotent_queue]
    async def execute(self):
        queue = await self.channel.declare_queue("ticket-purchase.outbound", durable=True)
        async with queue.iterator() as messages:
            async for m in messages:
                async with m.process(requeue=True):
                    e = json_loads(m.body)
                    if await self.processed.contains(e["id"]):
                        continue
                    await self.store.execute(e["data"]["purchaseId"], e["data"]["showtimeId"], e["data"]["seats"])
                    await self.processed.record(e["id"])
    # [/book:idempotent_queue]


# [book:queue_prefetch]
async def fair_dispatch(channel):
    await channel.set_qos(prefetch_count=1)


def small_batches() -> ShareConsumer:
    return ShareConsumer({"bootstrap.servers": KAFKA["bootstrap_servers"], "group.id": "ticket-issuance",
                          "share.acknowledgement.mode": "explicit", "max.poll.records": 5})
# [/book:queue_prefetch]


# [book:priority_queue]
async def issuance_queue(channel):
    return await channel.declare_queue("issuances", durable=True, arguments={"x-max-priority": 10})


async def request_issuance(channel, request: dict, counter: bool = False):
    await channel.default_exchange.publish(
        Message(json_dumps(request).encode(), delivery_mode=DeliveryMode.PERSISTENT,
                priority=9 if counter else 1),
        routing_key="issuances")
# [/book:priority_queue]


class PurchaseQueueWithRefusal:
    def __init__(self, channel, store: StoreReservation):
        self.channel, self.store = channel, store

    # [book:refusal_queue]
    async def execute(self):
        queue = await self.channel.declare_queue("ticket-purchase.outbound", durable=True, arguments={
            "x-queue-type": "quorum",
            "x-dead-letter-exchange": "ticket-purchase.outbound.dlx",
            "x-delivery-limit": 5})
        async with queue.iterator() as messages:
            async for m in messages:
                try:
                    e = json_loads(m.body)
                    await self.store.execute(e["data"]["purchaseId"], e["data"]["showtimeId"], e["data"]["seats"])
                    await m.ack()
                except (KeyError, ValueError):
                    await m.reject(requeue=False)
                except Exception:
                    await m.nack(requeue=True)
    # [/book:refusal_queue]


class KafkaPurchaseQueue:
    def __init__(self, store: StoreReservation):
        self.store = store

    # [book:kafka_new_queue]
    async def execute(self):
        queue = shared_consumer("ticket-purchase.outbound", group="ticket-issuance")
        while True:
            for m in await asyncio.to_thread(queue.poll, 1.0):
                if m.error():
                    continue
                e = json_loads(m.value())
                try:
                    await self.store.execute(e["data"]["purchaseId"], e["data"]["showtimeId"], e["data"]["seats"])
                    queue.acknowledge(m, AcknowledgeType.ACCEPT)
                except (KeyError, ValueError):
                    queue.acknowledge(m, AcknowledgeType.REJECT)
                except Exception:
                    queue.acknowledge(m, AcknowledgeType.RELEASE)
            await asyncio.to_thread(queue.commit_sync)
    # [/book:kafka_new_queue]


class PurchaseSubscription:
    def __init__(self, channel, store: StoreReservation):
        self.channel, self.store = channel, store

    # [book:new_topic]
    async def execute(self):
        purchases = await self.channel.declare_exchange("ticket-purchase.outbound", type="topic", durable=True)
        queue = await self.channel.declare_queue("ticket-issuance.inbound", durable=True)
        await queue.bind(purchases, routing_key="purchases.PurchaseCreated")
        async with queue.iterator() as messages:
            async for m in messages:
                async with m.process():
                    e = json_loads(m.body)
                    await self.store.execute(e["data"]["purchaseId"], e["data"]["showtimeId"], e["data"]["seats"])
    # [/book:new_topic]


class MovieConsumer:
    def __init__(self, showtimes: ShowtimeCopy):
        self.showtimes = showtimes

    # [book:new_dbps]
    async def execute(self):
        async for msg in consumer("movie-management.outbound", group="showtime-issuance"):
            e = msg.value
            if e["type"] in ("ShowtimeScheduled", "ShowtimeChanged"):
                await self.showtimes.store(e["data"]["showtimeId"], e["data"]["screen"], e["data"]["start"])
            elif e["type"] == "ShowtimeCanceled":
                await self.showtimes.remove(e["data"]["showtimeId"])
    # [/book:new_dbps]


class GrpcIssuance:
    def __init__(self, issue):
        self.issue = issue

    async def IssueTickets(self, request, context):
        tickets = await self.issue.execute(request.purchase_id, request.correlation_id)
        return {"tickets": tickets}
