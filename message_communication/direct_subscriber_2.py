"""Direct Subscriber: trecho do livro, ilustrativo."""
# contexto: canal, json, notificar
# [livro]
fila = await canal.declare_queue(exclusive=True)                  # some com a conexão
await fila.bind("compra-ingressos.outbound", routing_key="compra-ingressos.CompraConfirmada")
async with fila.iterator() as mensagens:
    async for m in mensagens:
        async with m.process():                                   # confirma depois de tratar
            d = json.loads(m.body)["data"]
            await notificar.executar(d["clienteId"], d["compraId"])
# [/livro]
