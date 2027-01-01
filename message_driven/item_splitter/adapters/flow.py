from common.kafka import consumer, producer

from ..model.division import items


# [book:176]
async def execute():
    async for msg in consumer("purchase_events", group="item-splitter"):
        for item in items(msg.value):
            await producer.send_and_wait("purchase_items", key=msg.value["id"], value=item)
# [/book:176]
