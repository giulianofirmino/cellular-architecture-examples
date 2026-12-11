"""Exclusive (1:1): trecho do livro, ilustrativo."""
# contexto: AIOKafkaConsumer, KAFKA
# [livro]
consumidor = AIOKafkaConsumer("compra-ingressos.outbound", bootstrap_servers=KAFKA,
                              group_id="emissao-ingressos")   # cada partição: uma instância por vez
await consumidor.start()
# [/livro]
