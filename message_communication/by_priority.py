"""By Priority: trecho do livro, ilustrativo."""
# contexto: ao_receber, fila
# [livro]
await fila.consume(ao_receber, arguments={"x-priority": 10})   # consumidor preferido
await fila.consume(ao_receber, arguments={"x-priority": 1})    # alternativo
# [/livro]
