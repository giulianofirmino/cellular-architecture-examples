from __future__ import annotations

import copy

from .model import DomainEvent
from .ports import VersionConflict


class RepositoryInMemory:
    def __init__(self):
        self.payload: dict[str, object] = {}

    async def por_id(self, id: str):
        a = self.payload.get(id)
        return copy.deepcopy(a) if a is not None else None

    async def save(self, aggregate) -> None:
        current = self.payload.get(aggregate.id)
        if current is not None and current.version != aggregate.version:
            raise VersionConflict(aggregate.id)
        aggregate.version += 1
        stored = copy.deepcopy(aggregate)
        if hasattr(stored, "_events"):
            stored._events = []
        self.payload[aggregate.id] = stored

    def all(self) -> list:
        return [copy.deepcopy(a) for a in self.payload.values()]


class EventsInMemory:
    def __init__(self):
        self.published: list[tuple[DomainEvent, str | None]] = []

    async def publish(self, event: DomainEvent, correlation: str | None = None) -> None:
        self.published.append((event, correlation))

    def types(self) -> list[str]:
        return [e.type for e, _ in self.published]


class CommandsInMemory:
    def __init__(self):
        self.sent: list[tuple[str, str, dict, str | None]] = []

    async def send(self, destination: str, type: str, payload: dict, correlation: str | None = None) -> None:
        self.sent.append((destination, type, payload, correlation))
