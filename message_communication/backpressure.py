"""Backpressure: trecho do livro, ilustrativo."""
# contexto: asyncio, buffer, sub
# [livro]
while True:
    espaco = 100 - len(buffer)
    if espaco > 0:
        buffer.extend(await sub.fetch(min(espaco, 10)))   # pede só o que cabe
    else:
        await asyncio.sleep(0.1)                          # reduz a demanda: o backlog fica no stream
# [/livro]
