"""Casos de uso do BFF em Event-Driven: comprar, acompanhar e projetar os eventos no modelo de leitura."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Protocol

from ..modelo.compra_na_tela import PROCESSANDO, SITUACAO


class Leitura(Protocol):
    async def gravar(self, compra_id: str, situacao: str, atualizado_em: str) -> None: ...
    async def compra(self, compra_id: str) -> dict | None: ...


class CompraIngressos(Protocol):
    async def criar(self, pedido: dict) -> dict: ...


class Comprar:
    def __init__(self, compras: CompraIngressos, leitura: Leitura):
        self.compras, self.leitura = compras, leitura

    # [livro:novo_bff_comprar]
    async def executar(self, pedido: dict) -> dict:
        compra = await self.compras.criar(pedido)                               # chamada ao endpoint: aceito na hora, segue assíncrono
        await self.leitura.gravar(compra["id"], PROCESSANDO, datetime.now(timezone.utc).isoformat())
        return {"id": compra["id"], "situacao": PROCESSANDO}
    # [/livro:novo_bff_comprar]


class Acompanhar:
    def __init__(self, leitura: Leitura):
        self.leitura = leitura

    async def executar(self, compra_id: str) -> dict | None:
        return await self.leitura.compra(compra_id)                             # modelo local, sem chamar o domínio


class Projetar:
    def __init__(self, leitura: Leitura):
        self.leitura = leitura

    # [livro:novo_bff_projection]
    async def executar(self, evento: dict) -> None:
        if evento["type"] in SITUACAO:
            await self.leitura.gravar(evento["data"]["compraId"], SITUACAO[evento["type"]], evento["time"])
    # [/livro:novo_bff_projection]
