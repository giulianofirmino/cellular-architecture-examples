from __future__ import annotations

from common.eventstore import payload
from common.kafka import TopicPartition, consumer

from our_cinema.ticket_issuance.application.choreography import StoreReservation


# [book:confirma_after]
async def confirm_after(store: StoreReservation):
    purchases = consumer("ticket-purchase.outbound", group="ticket-issuance", auto_commit=False)
    async for msg in purchases:
        e = msg.value
        if e["type"] == "PurchaseCreated":
            await store.execute(e["data"]["purchaseId"], e["data"]["showtimeId"], e["data"]["seats"])
        await purchases.commit({TopicPartition(msg.topic, msg.partition): msg.offset + 1})
# [/book:confirma_after]


# [book:confirma_before]
async def confirm_before(store: StoreReservation):
    purchases = consumer("ticket-purchase.outbound", group="ticket-issuance", auto_commit=False)
    async for msg in purchases:
        await purchases.commit({TopicPartition(msg.topic, msg.partition): msg.offset + 1})
        e = msg.value
        if e["type"] == "PurchaseCreated":
            await store.execute(e["data"]["purchaseId"], e["data"]["showtimeId"], e["data"]["seats"])
# [/book:confirma_before]


# [book:confirma_esdb]
async def confirm_after_esdb(eventstore, store: StoreReservation):
    subscription = await eventstore.read_subscription_to_stream("ticket-issuance", "$ce-purchase")
    async for event in subscription:
        try:
            if event.type == "PurchaseCreated":
                d = payload(event)
                await store.execute(d["purchaseId"], d["showtimeId"], d["seats"])
            await subscription.ack(event)
        except Exception:
            await subscription.nack(event, action="retry")
# [/book:confirma_esdb]
