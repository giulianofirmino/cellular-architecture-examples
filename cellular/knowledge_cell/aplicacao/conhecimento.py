"""Casos de uso da Knowledge Cell (Base de Sinopses): indexar e buscar, iguais em todos os estilos.

O modelo de embeddings e a base vetorial ficam atrás das portas Embeddings e Base.
"""
from __future__ import annotations

from typing import Protocol


class Embeddings(Protocol):
    async def de_documentos(self, textos: list[str]) -> list[list[float]]: ...
    async def de_pergunta(self, texto: str) -> list[float]: ...


class Base(Protocol):
    async def substituir(self, id: str, trechos: list[str], vetores: list[list[float]]) -> None: ...
    async def mais_proximos(self, vetor: list[float], k: int) -> list[dict]: ...


# [livro:kc_trechos]
def dividir_em_trechos(texto: str, maximo: int = 800) -> list[str]:
    """Junta parágrafos até o limite: um trecho grande mistura assuntos, um pequeno perde o contexto."""
    trechos, atual = [], []
    for p in (p.strip() for p in texto.split("\n\n")):
        if not p:
            continue
        if atual and len("\n\n".join(atual + [p])) > maximo:
            trechos.append("\n\n".join(atual))
            atual = []
        atual.append(p)
    return trechos + (["\n\n".join(atual)] if atual else [])
# [/livro:kc_trechos]


# [livro:conhecimento]
class Indexar:
    # [omitir]
    def __init__(self, embeddings: Embeddings, base: Base):
        self.embeddings, self.base = embeddings, base

    # [/omitir]
    async def executar(self, id: str, texto: str) -> None:
        trechos = dividir_em_trechos(texto)
        # a nova versão substitui a anterior de uma vez: o agente nunca lê as duas misturadas
        await self.base.substituir(id, trechos, await self.embeddings.de_documentos(trechos))


class Buscar:
    # [omitir]
    def __init__(self, embeddings: Embeddings, base: Base, k: int = 4, minimo: float = 0.5):
        self.embeddings, self.base, self.k, self.minimo = embeddings, base, k, minimo

    # [/omitir]
    async def executar(self, pergunta: str) -> list[dict]:
        vetor = await self.embeddings.de_pergunta(pergunta)          # a pergunta também vira vetor
        return [t for t in await self.base.mais_proximos(vetor, self.k)
                if t["similaridade"] >= self.minimo]                 # longe demais não ajuda
# [/livro:conhecimento]
