"""By Key: trecho do livro, ilustrativo."""
# contexto: evento, json, produtor
# [livro]
await produtor.send_and_wait("compra-ingressos.outbound", key=evento["data"]["compraId"].encode(),
                              value=json.dumps(evento).encode())
# [/livro]
