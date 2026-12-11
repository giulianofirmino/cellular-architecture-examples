"""Entradas da Compra de Ingressos que não são requisições: o expirador e as reações a eventos."""
from __future__ import annotations

import asyncio

from comum.kafka import consumidor
from nosso_cinema.compra_ingressos.aplicacao import CancelarComprasSessao, ConfirmarCompra, ExpirarCompra

from ..saida.postgres import PrazosPostgres


class Expirador:
    def __init__(self, prazos: PrazosPostgres, expirar: ExpirarCompra):
        self.prazos, self.expirar = prazos, expirar

    # [livro:119]
    # expirador: a cada minuto, compras ainda sem pagamento depois do prazo expiram
    async def executar(self):
        while True:
            for prazo in await self.prazos.vencidos():
                await self.expirar.executar(prazo["compra_id"], prazo["correlacao"])   # libera os assentos e publica CompraExpirada
            await asyncio.sleep(60)
    # [/livro:119]


async def reagir(confirmar: ConfirmarCompra, cancelar_da_sessao: CancelarComprasSessao):
    """Coreografia: a Compra confirma quando o pagamento é aprovado e cancela quando a sessão cai."""
    async for msg in consumidor(["carrinho-compras.outbound", "gestao-filmes.outbound"], grupo="compra-ingressos"):
        e = msg.value
        if e["type"] == "PagamentoAprovado":
            await confirmar.executar(e["data"]["compraId"], e["correlationid"])
        elif e["type"] == "SessaoCancelada":
            await cancelar_da_sessao.executar(e["data"]["sessaoId"], e["correlationid"])
