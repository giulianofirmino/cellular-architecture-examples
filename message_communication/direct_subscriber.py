"""Direct Subscriber: trecho do livro, ilustrativo."""
# contexto: ExchangeType, Message, canal, json_dumps, mensagem
# [livro]
saida = await canal.declare_exchange("compra-ingressos.outbound", ExchangeType.TOPIC, durable=True)
await saida.publish(Message(json_dumps(mensagem).encode()), routing_key=f"compra-ingressos.{mensagem['type']}")
# [/livro]
