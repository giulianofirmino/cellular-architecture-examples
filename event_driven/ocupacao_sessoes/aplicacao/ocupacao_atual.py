"""Caso de uso da Ocupação de Sessões: a ocupação atual, a partir do último snapshot."""
from __future__ import annotations

from typing import Protocol

from ..modelo.ocupacao import Ocupacao, reduzir

INTERVALO_SNAPSHOT = 100


class EventosDaSessao(Protocol):
    async def ultimo_snapshot(self, sessao_id: str) -> tuple[Ocupacao, int] | None: ...
    async def desde(self, sessao_id: str, revisao: int) -> list[tuple[str, dict, int]]: ...
    async def gravar_snapshot(self, sessao_id: str, ocupacao: Ocupacao, revisao: int) -> None: ...


class OcupacaoAtual:
    def __init__(self, sessoes: EventosDaSessao):
        self.sessoes = sessoes

    # [livro:91]
    async def executar(self, sessao_id: str) -> Ocupacao:
        snapshot = await self.sessoes.ultimo_snapshot(sessao_id)
        ocupacao, revisao = snapshot or (Ocupacao(), -1)
        inicio = revisao
        for tipo, data, posicao in await self.sessoes.desde(sessao_id, revisao):   # sem full scan
            ocupacao, revisao = reduzir(ocupacao, tipo, data), posicao
        if revisao - inicio >= INTERVALO_SNAPSHOT:              # novo checkpoint a cada 100 eventos
            await self.sessoes.gravar_snapshot(sessao_id, ocupacao, revisao)
        return ocupacao
    # [/livro:91]
