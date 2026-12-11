"""At-Most-Once: trecho do livro, ilustrativo."""
# contexto: AIOKafkaConsumer, KAFKA, atualizar_mapa
# [livro]
consumidor = AIOKafkaConsumer("ocupacao-sessoes.outbound", bootstrap_servers=KAFKA,
                              auto_offset_reset="latest")      # sem posição guardada: depois da queda, só o que vier
async for mensagem in consumidor:
    await atualizar_mapa(mensagem)
# [/livro]
