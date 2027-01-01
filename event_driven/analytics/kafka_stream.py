from common.kafka import consumer


# [book:new_stream]
async def execute(analytics):
    async for msg in consumer("ticket-purchase.outbound", group="analytics", since_start=True):
        await analytics.record(msg.value)
# [/book:new_stream]
