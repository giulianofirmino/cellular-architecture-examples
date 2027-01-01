from __future__ import annotations

from uuid import uuid4

from signals import Signal


class AlertFraud:
    def __init__(self, signals):
        self.signals = signals

    # [book:sd_alert]
    async def execute(self, cpf: str, level: str, valid_until: str) -> None:
        await self.signals.emit(Signal.alert("FraudDetected", correlationid=str(uuid4()),
                                             data={"cpf": cpf, "level": level, "validUntil": valid_until}))
    # [/book:sd_alert]
