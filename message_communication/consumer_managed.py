"""Consumer-Managed: trecho do livro, ilustrativo."""
# contexto: buffer, consumidor
# [livro]
if len(buffer) > 100:
    consumidor.pause(*consumidor.assignment())
elif len(buffer) < 20:
    consumidor.resume(*consumidor.assignment())
lotes = await consumidor.getmany(timeout_ms=100)     # a busca continua, e o consumidor fica no grupo
# [/livro]
