"""Pull: trecho do livro, ilustrativo."""
# contexto: consumidor, emitir
# [livro]
while True:
    lotes = await consumidor.getmany(max_records=10, timeout_ms=1000)   # o consumidor pede
    for mensagens in lotes.values():
        for mensagem in mensagens:
            await emitir(mensagem)
# [/livro]
