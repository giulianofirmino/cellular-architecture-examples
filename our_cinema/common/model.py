from __future__ import annotations

import re
from dataclasses import dataclass, field, fields
from datetime import datetime, timezone
from uuid import uuid4


def now() -> datetime:
    return datetime.now(timezone.utc)


def new_id() -> str:
    return str(uuid4())


def _camel(name: str) -> str:
    return re.sub(r"_([a-z])", lambda m: m.group(1).upper(), name)


@dataclass(frozen=True)
class DomainEvent:
    kind = "event"

    @property
    def type(self) -> str:
        return type(self).__name__

    def payload(self) -> dict:
        def amount(v):
            if isinstance(v, (list, tuple)):
                return [amount(x) for x in v]
            if hasattr(v, "__dataclass_fields__"):
                return {_camel(f.name): amount(getattr(v, f.name)) for f in fields(v)}
            if isinstance(v, datetime):
                return v.isoformat()
            return v
        return {_camel(f.name): amount(getattr(self, f.name)) for f in fields(self)}


@dataclass(frozen=True)
class Refusal(DomainEvent):
    kind = "error"


class BusinessRule(Exception):
    code = "BUSINESS_RULE"


@dataclass(frozen=True)
class Money:
    cents: int

    def __add__(self, other: Money) -> Money:
        return Money(self.cents + other.cents)

    def half(self) -> Money:
        return Money(self.cents // 2)

    @staticmethod
    def reais(reais: float) -> Money:
        return Money(round(reais * 100))


@dataclass
class Aggregate:
    version: int = field(default=0, kw_only=True)
    _events: list = field(default_factory=list, init=False, repr=False, compare=False)

    def record(self, event: DomainEvent) -> DomainEvent:
        self._events.append(event)
        return event

    @property
    def pending_events(self) -> list[DomainEvent]:
        return list(self._events)

    def withdraw_events(self) -> list[DomainEvent]:
        events, self._events = self._events, []
        return events
