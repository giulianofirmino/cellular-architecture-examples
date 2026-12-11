"""Caso de uso da Detecção de Fraudes: alertar todos os interessados de que um CPF está sob suspeita."""
from __future__ import annotations

from uuid import uuid4

from signals import Signal


class AlertarFraude:
    def __init__(self, signals):
        self.signals = signals

    # [livro:sd_alerta]
    # Detecção de Fraudes
    async def executar(self, cpf: str, nivel: str, valido_ate: str) -> None:
        await self.signals.emit(Signal.alert("FraudeDetectada", correlationid=str(uuid4()),
                                             data={"cpf": cpf, "nivel": nivel, "validoAte": valido_ate}))
    # [/livro:sd_alerta]
