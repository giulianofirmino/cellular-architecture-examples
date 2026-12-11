"""Single Active Consumer (SAC): trecho do livro, ilustrativo."""
# contexto: ao_receber, consumidor
# [livro]
await consumidor.subscribe("compra-ingressos.outbound", ao_receber,
                          properties={"single-active-consumer": "true", "name": "emissao-ingressos"})
# [/livro]
