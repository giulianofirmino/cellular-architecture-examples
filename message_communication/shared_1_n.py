"""Shared (1:N): trecho do livro, ilustrativo."""
# contexto: emitir, js
# [livro]
sub = await js.pull_subscribe("compra-ingressos.>", durable="emissao-ingressos")   # o mesmo em todas as instâncias
for mensagem in await sub.fetch(10):
    await emitir(mensagem); await mensagem.ack()
# [/livro]
