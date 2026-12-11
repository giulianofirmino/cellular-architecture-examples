"""Push: trecho do livro, ilustrativo."""
# contexto: emitir, fila
# [livro]
async def ao_receber(mensagem):
    await emitir(mensagem); await mensagem.ack()

await fila.consume(ao_receber)        # o broker inicia cada entrega
# [/livro]
