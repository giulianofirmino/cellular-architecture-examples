from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import uuid4


@dataclass
class Message:
    kind: str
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


def _message(kind: str, type: str, data: dict, origin: "Message | dict | None", source: str) -> Message:
    corr = None
    if isinstance(origin, dict):
        corr = origin.get("correlationid")
    elif origin is not None:
        corr = getattr(origin, "correlationid", None)
    return Message(kind=kind, type=type, data=data, source=source, correlationid=corr or str(uuid4()))


def event(type: str, data: dict, origin=None, source: str = "") -> Message:
    return _message("event", type, data, origin, source)


def command(type: str, data: dict, origin=None, source: str = "") -> Message:
    return _message("command", type, data, origin, source)


def error(type: str, data: dict, origin=None, source: str = "") -> Message:
    return _message("error", type, data, origin, source)


__all__ = ["Message", "event", "command", "error", "datetime", "timedelta", "timezone", "uuid4", "Any"]
