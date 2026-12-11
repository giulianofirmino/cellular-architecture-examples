"""Caso de uso da Ocupação de Sessões: a ocupação atual de uma sessão, já agregada pelo banco."""
from __future__ import annotations

from ..modelo.ocupacao import Ocupacao


class OcupacaoAtual:
    def __init__(self, sinais):
        self.sinais = sinais                     # os sinais e as agregações guardados pela própria célula

    async def executar(self, sessao_id: str) -> Ocupacao:
        return await self.sinais.ocupacao(sessao_id) or Ocupacao()
