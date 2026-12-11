"""Adaptador do Router: lê `compra-ingressos.outbound` e grava cada evento no canal do seu destino."""
from comum.kafka import consumidor, producer

from ..modelo.rotas import destino


# [livro:167]
async def executar():
    async for msg in consumidor("compra-ingressos.outbound", grupo="router-compras"):
        await producer.send_and_wait(destino(msg.value), key=msg.key, value=msg.value)
# [/livro:167]
