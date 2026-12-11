"""Entrada do Compositor de Compras: um único inbound, com os eventos de todos os contextos que compõem a visão."""
from __future__ import annotations

from comum.kafka import consumidor

from ...aplicacao.compor import Compor


async def executar(compor: Compor):
    # [livro:ed_inbound_unico]
    async for msg in consumidor(["compositor-compras.inbound"], grupo="compositor-compras"):
        e = msg.value                                                   # um só canal, particionado pela compra
        await compor.executar(e["type"], e["data"], versao=msg.offset)   # todos os eventos da compra na mesma partição
    # [/livro:ed_inbound_unico]
