"""Adaptador do Filter: lê `compras_eventos`, aplica a regra e grava em `compras_aprovadas`."""
from comum.kafka import consumidor, producer

from ..modelo.regra import interessa


# [livro:160]
async def executar():
    async for msg in consumidor("compras_eventos", grupo="filter-compras-aprovadas"):
        if not interessa(msg.value):
            continue                                            # descartada
        await producer.send_and_wait("compras_aprovadas", key=msg.key, value=msg.value)
# [/livro:160]
