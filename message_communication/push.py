# context: issue, queue
# [book]
async def on_receive(message):
    await issue(message); await message.ack()

await queue.consume(on_receive)
# [/book]
