from __future__ import annotations

from common.events import envelope
from common.kafka import KAFKA, AIOKafkaProducer, NewTopic, admin, consumer
from our_cinema.ticket_purchase.model import Purchase

SOURCE = "ticket-purchase-msrv"


# [book:kafka_store_topic]
async def create_topic_store() -> None:
    await admin.create_topics([NewTopic(
        name="ticket-purchase.outbound", num_partitions=12, replication_factor=3,
        topic_configs={
            "retention.ms": "-1",
            "retention.bytes": "-1",
            "remote.storage.enable": "true",
            "local.retention.ms": "604800000",
        })])
# [/book:kafka_store_topic]


class PurchasesInTopic:
    def __init__(self):
        self.producer = AIOKafkaProducer(enable_idempotence=True, **KAFKA)
        self.state: dict[str, Purchase] = {}

    # [book:77]
    async def save(self, purchase: Purchase) -> None:
        for event in purchase.pending_events:
            await self.producer.send_and_wait("ticket-purchase.outbound", key=purchase.id, value=envelope(event, SOURCE))
        purchase.version += 1
    # [/book:77]

    # [book:78]
    async def rebuild(self) -> None:
        async for msg in consumer("ticket-purchase.outbound", group="purchase-rebuilder", since_start=True):
            event = msg.value
            purchase_id = event["data"]["purchaseId"]
            self.state[purchase_id] = Purchase.apply(self.state.get(purchase_id), event["type"], event["data"])
    # [/book:78]

    async def por_id(self, purchase_id: str) -> Purchase | None:
        return self.state.get(purchase_id)
