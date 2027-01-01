from __future__ import annotations

from common.kafka import consumer
from common.web import app, json, json_loads

from ...application.consolidate import CustomerPurchases, Consolidate


# [book:new_vas]
async def consume(consolidate: Consolidate):
    async for msg in consumer(["ticket-purchase.outbound", "ticket-issuance.outbound"], group="my-tickets-vas"):
        await consolidate.execute(msg.value)
# [/book:new_vas]


def routes(purchases: CustomerPurchases):
    # [book:new_vas_api]
    @app.get("/customers/{id}/purchases")
    async def customer_purchases(req):
        return json(await purchases.customer(req.params["id"]))
    # [/book:new_vas_api]


# [book:topic_rabbitmq]
async def subscribe(channel, consolidate: Consolidate):
    purchases = await channel.declare_exchange("ticket-purchase.outbound", type="topic", durable=True)
    payments = await channel.declare_exchange("shopping-cart.outbound", type="topic", durable=True)
    queue = await channel.declare_queue("my-tickets.inbound", durable=True)
    await queue.bind(purchases, routing_key="ticket-purchase.#")
    await queue.bind(payments, routing_key="shopping-cart.PaymentApproved")
    async with queue.iterator() as messages:
        async for m in messages:
            async with m.process():
                await consolidate.execute(json_loads(m.body))
# [/book:topic_rabbitmq]
