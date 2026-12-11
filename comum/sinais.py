"""Adaptadores das portas do núcleo sobre o Signal Client (Signal-Driven e células de sinais).

O caso de uso publica um evento do domínio ou envia um comando; aqui ele vira um sinal com o mesmo
nome e com o kind do evento: uma recusa de negócio (kind: error) vira Signal.error.
"""
from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "signal_driven"))   # a biblioteca signals

from signals import Signal  # noqa: E402

FABRICAS = {"event": Signal.event, "command": Signal.command, "result": Signal.result, "error": Signal.error,
            "failure": Signal.failure, "question": Signal.question, "answer": Signal.answer, "alert": Signal.alert}


class EventosComoSinais:
    """Porta Eventos: cada evento do domínio é emitido como um sinal da sua natureza."""

    def __init__(self, signals):
        self.signals = signals

    # [livro:eventos_como_sinais]
    async def publicar(self, evento, correlacao: str | None = None) -> None:
        sinal = FABRICAS[evento.kind](evento.tipo, correlationid=correlacao, data=evento.dados())
        await self.signals.emit(sinal)                    # id, source e time ficam com a biblioteca
    # [/livro:eventos_como_sinais]


class ComandosComoSinais:
    """Porta Comandos: o comando é um sinal; quem declarou interesse nele o executa."""

    def __init__(self, signals):
        self.signals = signals

    # [livro:comandos_como_sinais]
    async def enviar(self, destino: str, tipo: str, dados: dict, correlacao: str | None = None) -> None:
        await self.signals.emit(Signal.command(tipo, correlationid=correlacao, data=dados))
    # [/livro:comandos_como_sinais]
