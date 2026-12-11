"""Prefetch Limit: trecho do livro, ilustrativo."""
# contexto: AIOKafkaConsumer, KAFKA
# [livro]
AIOKafkaConsumer("compra-ingressos.outbound", bootstrap_servers=KAFKA, group_id="emissao-ingressos",
                 max_partition_fetch_bytes=262144,   # o quanto se busca antecipadamente de cada partição
                 fetch_max_bytes=1048576)            # o tamanho de cada busca
# [/livro]
