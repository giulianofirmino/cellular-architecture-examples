"""Envelope CloudEvents usado em todas as mensagens do livro."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4


@dataclass
class Mensagem:
    kind: str                       # event, command, error, failure, question, answer, alert
    type: str
    data: dict = field(default_factory=dict)
    source: str = ""
    id: str = field(default_factory=lambda: str(uuid4()))
    time: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    correlationid: str | None = None
    specversion: str = "1.0"

    @property
    def correlation_id(self) -> str | None:
        return self.correlationid


def _mensagem(kind: str, tipo: str, data: dict, origem: "Mensagem | dict | None", source: str) -> Mensagem:
    corr = None
    if isinstance(origem, dict):
        corr = origem.get("correlationid")
    elif origem is not None:
        corr = getattr(origem, "correlationid", None)
    return Mensagem(kind=kind, type=tipo, data=data, source=source, correlationid=corr or str(uuid4()))


def evento(tipo: str, data: dict, origem=None, source: str = "") -> Mensagem:
    return _mensagem("event", tipo, data, origem, source)


def comando(tipo: str, data: dict, origem=None, source: str = "") -> Mensagem:
    return _mensagem("command", tipo, data, origem, source)


def erro(tipo: str, data: dict, origem=None, source: str = "") -> Mensagem:
    return _mensagem("error", tipo, data, origem, source)


__all__ = ["Mensagem", "evento", "comando", "erro", "datetime", "timedelta", "timezone", "uuid4", "Any"]
