from __future__ import annotations

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parents[1] / "signal_driven"))

from signals import Signal  # noqa: E402

FACTORIES = {"event": Signal.event, "command": Signal.command, "result": Signal.result, "error": Signal.error,
            "failure": Signal.failure, "question": Signal.question, "answer": Signal.answer, "alert": Signal.alert}


class EventsAsSignals:
    def __init__(self, signals):
        self.signals = signals

    # [book:events_as_signals]
    async def publish(self, event, correlation: str | None = None) -> None:
        signal = FACTORIES[event.kind](event.type, correlationid=correlation, data=event.payload())
        await self.signals.emit(signal)
    # [/book:events_as_signals]


class CommandsAsSignals:
    def __init__(self, signals):
        self.signals = signals

    # [book:commands_as_signals]
    async def send(self, destination: str, type: str, payload: dict, correlation: str | None = None) -> None:
        await self.signals.emit(Signal.command(type, correlationid=correlation, data=payload))
    # [/book:commands_as_signals]
