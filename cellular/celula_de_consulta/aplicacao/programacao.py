"""Casos de uso da Consultation Cell (Consulta de Filmes): a programação de um filme.

Em Request-Driven, a programação é composta a cada consulta; nos outros estilos, é lida de um
modelo de leitura que a Projection mantém com os eventos da Gestão de Filmes.
"""
from __future__ import annotations

import asyncio
from typing import Protocol


class GestaoFilmes(Protocol):
    async def filme(self, filme_id: str) -> dict: ...
    async def sessoes(self, filme_id: str) -> list[dict]: ...


class Leitura(Protocol):
    async def programacao(self, filme_id: str) -> dict: ...
    async def aplicar(self, tipo: str, dados: dict) -> None: ...


class ComporProgramacao:
    def __init__(self, filmes: GestaoFilmes):
        self.filmes = filmes

    # [livro:230]
    async def executar(self, filme_id: str) -> dict:
        filme, sessoes = await asyncio.gather(self.filmes.filme(filme_id), self.filmes.sessoes(filme_id))
        return {**filme, "sessoes": sessoes}
    # [/livro:230]


class LerProgramacao:
    def __init__(self, leitura: Leitura):
        self.leitura = leitura

    async def executar(self, filme_id: str) -> dict:
        return await self.leitura.programacao(filme_id)


class Projetar:
    """Projection: FilmeCadastrado, SessaoProgramada, SessaoAlterada e SessaoCancelada."""

    def __init__(self, leitura: Leitura):
        self.leitura = leitura

    async def executar(self, tipo: str, dados: dict) -> None:
        await self.leitura.aplicar(tipo, dados)
