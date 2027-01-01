from __future__ import annotations

import json

from common.kafka import KAFKA, AIOKafkaConsumer, ConsumerRebalanceListener

GROUP = "ticket-issuance"


class PositionInDatabase(ConsumerRebalanceListener):
    def __init__(self, db):
        self.db, self.kafka = db, None

    # [book:offset_in_database]
    async def on_partitions_assigned(self, partitions):
        for tp in partitions:
            next = await self.db.fetchval(
                "SELECT next FROM position WHERE group = $1 AND topic = $2 AND partition = $3",
                GROUP, tp.topic, tp.partition)
            if next is not None:
                self.kafka.seek(tp, next)
    # [/book:offset_in_database]

    async def on_partitions_revoked(self, partitions):
        pass


# [book:offset_in_database]

async def execute(db, store):
    position = PositionInDatabase(db)
    purchases = AIOKafkaConsumer(group_id=GROUP, enable_auto_commit=False,
                               value_deserializer=json.loads, **KAFKA)
    position.kafka = purchases
    purchases.subscribe(["ticket-purchase.outbound"], listener=position)
    await purchases.start()
    async for msg in purchases:
        e = msg.value
        async with db.transaction():
            if e["type"] == "PurchaseCreated":
                await store.execute(e["data"]["purchaseId"], e["data"]["showtimeId"], e["data"]["seats"])
            await db.execute(
                "INSERT INTO position (group, topic, partition, next) VALUES ($1, $2, $3, $4) "
                "ON CONFLICT (group, topic, partition) DO UPDATE SET next = EXCLUDED.next",
                GROUP, msg.topic, msg.partition, msg.offset + 1)
# [/book:offset_in_database]
