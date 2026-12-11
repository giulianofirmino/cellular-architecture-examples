"""Casos de uso da Presentation Cell (Checkout, um BFF): iguais em todos os estilos.

A célula é de entrega: não é dona de nenhum estado. Repassa o pedido ao domínio pela porta
Pedidos, responde às consultas pela porta Leitura e, na Projection, atualiza a leitura e avisa a
Notification Cell pela porta Avisos. Cada estilo implementa essas portas de um jeito.
"""
from __future__ import annotations

from typing import Protocol


class Pedidos(Protocol):
    async def criar_compra(self, pedido: dict) -> dict: ...


class Leitura(Protocol):
    async def compra(self, compra_id: str) -> dict | None: ...
    async def atualizar(self, compra_id: str, situacao: str) -> None: ...


class Avisos(Protocol):
    async def compra_atualizada(self, compra_id: str, situacao: str, correlacao: str | None) -> None: ...


class Comprar:
    def __init__(self, pedidos: Pedidos):
        self.pedidos = pedidos

    async def executar(self, pedido: dict) -> dict:
        return await self.pedidos.criar_compra(pedido)


class ConsultarCompra:
    def __init__(self, leitura: Leitura):
        self.leitura = leitura

    async def executar(self, compra_id: str) -> dict | None:
        return await self.leitura.compra(compra_id)


# [livro:projection_checkout]
class Projetar:
    """Projection: cada resultado da compra atualiza o modelo de leitura e vira um aviso à tela."""

    # [omitir]
    def __init__(self, leitura: Leitura, avisos: Avisos):
        self.leitura, self.avisos = leitura, avisos

    # [/omitir]
    async def executar(self, compra_id: str, situacao: str, correlacao: str | None = None) -> None:
        await self.leitura.atualizar(compra_id, situacao)
        await self.avisos.compra_atualizada(compra_id, situacao, correlacao)
# [/livro:projection_checkout]
