"""Adaptador do Splitter: lê `compras_eventos` e grava cada item em `itens_compra`, com a chave da compra."""
from comum.kafka import consumidor, producer

from ..modelo.divisao import itens


# [livro:176]
async def executar():
    async for msg in consumidor("compras_eventos", grupo="splitter-itens"):
        for item in itens(msg.value):
            await producer.send_and_wait("itens_compra", key=msg.value["id"], value=item)   # mesma partição
# [/livro:176]
