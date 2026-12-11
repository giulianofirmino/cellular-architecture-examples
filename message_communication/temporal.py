"""Temporal: trecho do livro, ilustrativo."""
# contexto: Message, atrasadas, compra_id, corpo, js, prazo, redis
# [livro]
# Scheduled: o NATS JetStream guarda a mensagem até o horário (9h em São Paulo)
await js.publish("prevenda.agendada", b"{}", headers={"Nats-Schedule": "@at 2026-12-12T12:00:00Z",
                                                     "Nats-Schedule-Target": "prevenda.aberta"})
# Delayed: a exchange do plugin de mensagens atrasadas do RabbitMQ segura a mensagem por 30 s
await atrasadas.publish(Message(corpo, headers={"x-delay": 30_000}), routing_key="emissao.tentativa")
# Recurring: um Job agendado a cada hora publica a conferência
await js.publish("ocupacao.conferir", b"{}")
# Deadline: uma fila ordenada pelo prazo, como um sorted set do Redis; sai primeiro o menor prazo
await redis.zadd("emissao.reemitir", {compra_id: prazo.timestamp()})
# [/livro]
