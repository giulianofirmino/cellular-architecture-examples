"""Cooperative: trecho do livro, ilustrativo."""
# contexto: ao_receber, consumidor
# [livro]
await consumidor.subscribe("compra-ingressos.outbound", ao_receber,
                          initial_credit=1)          # um chunk por vez; o cliente repõe o crédito a cada chunk entregue
# [/livro]
