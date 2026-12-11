"""Antipadrão: polling do pagamento. A solução é o callback (compra_ingressos/adaptadores/entrada/http.py)."""
import asyncio

from comum.web import http

CARRINHO_DE_COMPRAS = "http://carrinho-compras.nossocinema.internal"


async def esperar_pagamento(pagamento_id, ao_concluir):
    # [livro:21]
    # polling: uma chamada a cada 2 segundos, mesmo quando nada mudou
    while True:
        pagamento = (await http.get(f"{CARRINHO_DE_COMPRAS}/pagamentos/{pagamento_id}")).json()
        if pagamento["situacao"] != "PENDENTE":
            await ao_concluir(pagamento)
            break
        await asyncio.sleep(2)
    # [/livro:21]
