"""Multi Active Consumer (MAC): trecho do livro, ilustrativo."""
# contexto: AIOKafkaConsumer, KAFKA, iniciar
# [livro]
# três instâncias da Emissão de Ingressos, as três ativas
for _ in range(3):
    iniciar(AIOKafkaConsumer("compra-ingressos.outbound", bootstrap_servers=KAFKA, group_id="emissao-ingressos"))
# [/livro]
