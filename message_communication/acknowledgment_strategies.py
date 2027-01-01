# context: consumer, store, json
# [book]
async def on_receive(msg, context):
    await store.execute(json.loads(msg.body))
    await consumer.store_offset("ticket-purchase.outbound", "ticket-issuance",
                                  context.offset)
# [/book]
