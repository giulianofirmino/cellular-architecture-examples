"""At-Least-Once: trecho do livro, ilustrativo."""
# contexto: consumidor, emitir
# [livro]
async for mensagem in consumidor:
    await emitir(mensagem)                # pode ser executado de novo depois de uma queda
    await consumidor.commit()             # a posição avança só depois do efeito
# [/livro]
