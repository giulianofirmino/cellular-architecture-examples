"""Broker-Managed: trecho do livro, ilustrativo."""
# contexto: ConsumerConfig, js
# [livro]
await js.add_consumer("compra-ingressos", ConsumerConfig(durable_name="emissao-ingressos", max_ack_pending=100))
# [/livro]
