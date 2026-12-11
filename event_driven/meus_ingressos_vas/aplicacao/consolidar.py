"""Caso de uso do VAS Meus Ingressos em Event-Driven: consolidar, por cliente, as compras e os ingressos."""
from __future__ import annotations

from typing import Protocol


class ComprasDoCliente(Protocol):
    async def adicionar_compra(self, cliente_id: str, compra_id: str, sessao_id: str) -> None: ...
    async def adicionar_ingressos(self, compra_id: str, ingressos: list[str]) -> None: ...
    async def do_cliente(self, cliente_id: str) -> dict: ...


class Consolidar:
    def __init__(self, compras: ComprasDoCliente):
        self.compras = compras

    # [livro:novo_vas]
    async def executar(self, evento: dict) -> None:
        d = evento["data"]
        if evento["type"] == "CompraConfirmada":
            await self.compras.adicionar_compra(d["clienteId"], d["compraId"], d["sessaoId"])
        elif evento["type"] == "IngressosEmitidos":
            await self.compras.adicionar_ingressos(d["compraId"], d["ingressos"])
    # [/livro:novo_vas]
