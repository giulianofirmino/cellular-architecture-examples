# context: ExchangeType, Message, channel, json_dumps, message
# [book]
output = await channel.declare_exchange("ticket-purchase.outbound", ExchangeType.TOPIC, durable=True)
await output.publish(Message(json_dumps(message).encode()), routing_key=f"ticket-purchase.{message['type']}")
# [/book]
