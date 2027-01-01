import os

from common.kafka import consumer, producer

from ..model.enrichment import enrich

try:
    from motor.motor_asyncio import AsyncIOMotorClient
except ImportError:
    AsyncIOMotorClient = None


def customers():
    return AsyncIOMotorClient(os.environ.get("MONGO", "mongodb://mongo:27017")).cinema.customers


# [book:170]
async def execute(customers):
    async for msg in consumer("purchase_events", group="purchase-enricher"):
        customer = await customers.find_one({"_id": msg.value["customerId"]}) or {}
        await producer.send_and_wait("purchases_enriched", key=msg.key, value=enrich(msg.value, customer))
# [/book:170]
