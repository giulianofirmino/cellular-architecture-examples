"""Credit Grant: trecho do livro, ilustrativo."""
# contexto: ao_receber, cliente
# [livro]
consumidor = await cliente.subscribe("compra-ingressos.outbound", ao_receber, initial_credit=2)
# [/livro]
