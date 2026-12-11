"""Consumption: trecho do livro, ilustrativo."""
# contexto: RetentionPolicy, js
# [livro]
# reenvio de ingressos por e-mail: o ACK remove a mensagem do stream
await js.add_stream(name="emissao-ingressos", subjects=["emissao-ingressos.>"],
                    retention=RetentionPolicy.WORK_QUEUE)
# [/livro]
