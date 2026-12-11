"""Caso de uso do shell: compor a página da sessão a partir dos fragmentos de cada equipe.

O shell é uma aplicação de entrega: o seu modelo é a própria página, e ele não conhece as
regras de nenhum contexto. Um fragmento que falha não derruba a página.
"""
from __future__ import annotations

import asyncio
from typing import Protocol

INDISPONIVEL = "<p>Conteúdo indisponível no momento.</p>"


class Fragmentos(Protocol):
    async def buscar(self, equipe: str, nome: str, **parametros) -> str: ...


# [livro:7]
class ComporPaginaDaSessao:
    # [omitir]
    def __init__(self, fragmentos: Fragmentos, cabecalho: str = "<header>Nosso Cinema</header>"):
        self.fragmentos, self.cabecalho = fragmentos, cabecalho

    # [/omitir]
    async def executar(self, sessao_id: str) -> str:
        filme, compra = await asyncio.gather(                              # em paralelo
            self._ou_aviso("programacao", "filme", sessaoId=sessao_id),
            self._ou_aviso("checkout", "compra", sessaoId=sessao_id))
        return f"<!doctype html><html><body>{self.cabecalho}{filme}{compra}</body></html>"

    async def _ou_aviso(self, equipe, nome, **parametros) -> str:
        try:
            return await self.fragmentos.buscar(equipe, nome, **parametros)
        except Exception:                                                  # um fragmento não derruba a página
            return INDISPONIVEL
# [/livro:7]
