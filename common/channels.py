from __future__ import annotations

from datetime import timedelta
from typing import Awaitable, Callable

from common.messages import Message

Handler = Callable[[Message], "Awaitable[object] | object"]
HANDLERS: dict[str, Handler] = {}


def consume(channel: str, handler: Handler | None = None):
    def record(h: Handler) -> Handler:
        HANDLERS[channel] = h
        return h
    return record(handler) if handler else record


async def publish(channel: str, message, headers: dict | None = None, delay: float = 0, key: str | None = None):
    raise NotImplementedError(f"publish to {channel}: connect to the ecosystem's broker")


async def schedule(channel: str, message, em: timedelta):
    await publish(channel, message, delay=em.total_seconds())
