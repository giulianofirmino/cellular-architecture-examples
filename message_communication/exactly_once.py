"""Exactly-Once: trecho do livro, ilustrativo."""
# contexto: banco, ingressos, json, processados
# [livro]
async def ao_receber(mensagem):
    evento = json.loads(mensagem.body)
    async with banco.transacao():
        if await processados.existe(evento["id"]):
            await mensagem.ack(); return             # reentrega: o efeito já aconteceu
        await processados.registrar(evento["id"])
        await ingressos.reservar(evento["data"])
    await mensagem.ack()
# [/livro]
