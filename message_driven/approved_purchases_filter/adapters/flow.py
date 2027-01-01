from common.kafka import consumer, producer

from ..model.rule import interests


# [book:160]
async def execute():
    async for msg in consumer("purchase_events", group="approved-purchases-filter"):
        if not interests(msg.value):
            continue
        await producer.send_and_wait("purchases_approved", key=msg.key, value=msg.value)
# [/book:160]
