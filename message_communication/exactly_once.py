# context: database, tickets, json, processed
# [book]
async def on_receive(message):
    event = json.loads(message.body)
    async with database.transaction():
        if await processed.exists(event["id"]):
            await message.ack(); return
        await processed.record(event["id"])
        await tickets.reserve(event["data"])
    await message.ack()
# [/book]
