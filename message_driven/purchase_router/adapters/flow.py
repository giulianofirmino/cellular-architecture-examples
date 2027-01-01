from common.kafka import consumer, producer

from ..model.routes import destination


# [book:167]
async def execute():
    async for msg in consumer("ticket-purchase.outbound", group="purchase-router"):
        await producer.send_and_wait(destination(msg.value), key=msg.key, value=msg.value)
# [/book:167]
