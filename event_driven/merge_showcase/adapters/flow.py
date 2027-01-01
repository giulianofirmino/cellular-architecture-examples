from common.kafka import consumer, producer


# [book:173]
async def execute():
    async for msg in consumer(["movies_outbound", "products_outbound"], group="merge-showcase"):
        await producer.send_and_wait("showcase", key=msg.key, value=msg.value)
# [/book:173]
