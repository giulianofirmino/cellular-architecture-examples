"""Casos de uso da Facade Cell (API de Parceiros): iguais em todos os estilos.

A fachada expõe um contrato estável para os parceiros e traduz para o domínio. Pedidos e
Avisos são portas: cada estilo decide como o pedido chega ao domínio e como o parceiro é avisado.
"""
from __future__ import annotations

from typing import Protocol


class Pedidos(Protocol):
    async def criar_compra(self, pedido: dict) -> dict: ...      # devolve {"id": ...}


class Callbacks(Protocol):
    async def registrar(self, compra_id: str, url: str) -> None: ...


class Leitura(Protocol):
    async def atualizar(self, compra_id: str, situacao: str) -> None: ...


class Avisos(Protocol):
    async def compra_atualizada(self, compra_id: str, situacao: str, correlacao: str | None) -> None: ...


# [livro:fachada_criar]
class CriarCompraParceiro:
    # [omitir]
    def __init__(self, pedidos: Pedidos, callbacks: Callbacks):
        self.pedidos, self.callbacks = pedidos, callbacks

    # [/omitir]
    async def executar(self, pedido: dict) -> dict:
        resultado = await self.pedidos.criar_compra(pedido)
        if pedido.get("callbackUrl"):                    # a resposta final vai pelo webhook do parceiro
            await self.callbacks.registrar(resultado["id"], pedido["callbackUrl"])
        return resultado
# [/livro:fachada_criar]


class Projetar:
    def __init__(self, leitura: Leitura, avisos: Avisos):
        self.leitura, self.avisos = leitura, avisos

    async def executar(self, compra_id: str, situacao: str, correlacao: str | None = None) -> None:
        await self.leitura.atualizar(compra_id, situacao)
        await self.avisos.compra_atualizada(compra_id, situacao, correlacao)    # Notification Cell de parceiros
