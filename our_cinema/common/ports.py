from __future__ import annotations

from typing import Protocol, TypeVar

from .model import DomainEvent

A = TypeVar("A")


class Repository(Protocol[A]):
    async def por_id(self, id: str) -> A | None: ...

    async def save(self, aggregate: A) -> None:
        ...

class Events(Protocol):
    async def publish(self, event: DomainEvent, correlation: str | None = None) -> None: ...


class Commands(Protocol):
    async def send(self, destination: str, type: str, payload: dict, correlation: str | None = None) -> None: ...


class VersionConflict(Exception):
    ...
