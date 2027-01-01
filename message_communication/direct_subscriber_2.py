# context: channel, json, notify
# [book]
queue = await channel.declare_queue(exclusive=True)
await queue.bind("ticket-purchase.outbound", routing_key="ticket-purchase.PurchaseConfirmed")
async with queue.iterator() as messages:
    async for m in messages:
        async with m.process():
            d = json.loads(m.body)["data"]
            await notify.execute(d["customerId"], d["purchaseId"])
# [/book]
