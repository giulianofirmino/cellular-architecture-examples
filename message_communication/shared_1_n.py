# context: issue, js
# [book]
sub = await js.pull_subscribe("ticket-purchase.>", durable="ticket-issuance")
for message in await sub.fetch(10):
    await issue(message); await message.ack()
# [/book]
