"""Adaptador do Translator: lê `compras_aprovadas` e grava a compra no formato do Carrinho de Compras."""
from comum.kafka import consumidor, producer

from ..modelo.traducao import para_cobranca


# [livro:164]
async def executar():
    async for msg in consumidor("compras_aprovadas", grupo="translator-cobranca"):
        await producer.send_and_wait("compras_para_cobranca", key=msg.key, value=para_cobranca(msg.value))
# [/livro:164]
