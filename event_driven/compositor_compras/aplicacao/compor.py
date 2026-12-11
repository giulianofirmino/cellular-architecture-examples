"""Caso de uso do Compositor de Compras: aplicar cada evento à visão e tentar fechar a composição."""
from __future__ import annotations

from typing import Protocol

from ..modelo.visao import PARTES


class Visoes(Protocol):
    async def atualizar(self, compra_id: str, fonte: str, campos: dict, versao: int) -> None: ...
    async def fechar_se_completa(self, compra_id: str) -> bool: ...


class Compor:
    def __init__(self, visoes: Visoes):
        self.visoes = visoes

    # [livro:93]
    # [livro:94]
    async def executar(self, tipo: str, dados: dict, versao: int) -> bool:
        if tipo not in PARTES:
            return False
        fonte, campos = PARTES[tipo]
        await self.visoes.atualizar(dados["compraId"], fonte, campos(dados), versao)   # só os campos da fonte
        # [so:94]
        # executado logo após cada escrita: só a escrita que completou o documento fecha a composição
        # [/so]
        return await self.visoes.fechar_se_completa(dados["compraId"])
    # [/livro:94]
    # [/livro:93]
