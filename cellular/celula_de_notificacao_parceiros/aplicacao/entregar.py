"""Casos de uso da Notification Cell para sistemas externos: entregar e repetir as entregas.

Cada parceiro assina os tipos que lhe interessam; uma entrega que falha fica registrada e é
repetida depois, só para aquele parceiro.
"""
from __future__ import annotations

from typing import Protocol


class Assinaturas(Protocol):
    async def de(self, tipo: str) -> list: ...           # [{url, token}]


class Pendentes(Protocol):
    async def registrar(self, assinatura, tipo: str, dados: dict) -> None: ...
    async def retirar(self) -> list: ...


class Parceiros(Protocol):
    async def chamar(self, assinatura, tipo: str, dados: dict) -> None: ...


# [livro:239]
class Entregar:
    # [omitir]
    def __init__(self, assinaturas: Assinaturas, pendentes: Pendentes, parceiros: Parceiros):
        self.assinaturas, self.pendentes, self.parceiros = assinaturas, pendentes, parceiros

    # [/omitir]
    async def executar(self, tipo: str, dados: dict) -> None:
        for assinatura in await self.assinaturas.de(tipo):
            await self.entregar_a(assinatura, tipo, dados)

    async def entregar_a(self, assinatura, tipo, dados):
        try:
            await self.parceiros.chamar(assinatura, tipo, dados)
        except Exception:
            await self.pendentes.registrar(assinatura, tipo, dados)    # nova tentativa depois, só para esta assinatura

    async def repetir(self) -> None:                                   # acionado por um Job
        for p in await self.pendentes.retirar():
            await self.entregar_a(p.assinatura, p.tipo, p.dados)
# [/livro:239]
