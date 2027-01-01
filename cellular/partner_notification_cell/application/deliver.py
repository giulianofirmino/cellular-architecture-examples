from __future__ import annotations

from typing import Protocol


class Subscriptions(Protocol):
    async def de(self, type: str) -> list: ...


class Pending(Protocol):
    async def record(self, subscription, type: str, payload: dict) -> None: ...
    async def withdraw(self) -> list: ...


class Partners(Protocol):
    async def call(self, subscription, type: str, payload: dict) -> None: ...


# [book:239]
class Deliver:
    # [omit]
    def __init__(self, subscriptions: Subscriptions, pending: Pending, partners: Partners):
        self.subscriptions, self.pending, self.partners = subscriptions, pending, partners

    # [/omit]
    async def execute(self, type: str, payload: dict) -> None:
        for subscription in await self.subscriptions.de(type):
            await self.deliver_to(subscription, type, payload)

    async def deliver_to(self, subscription, type, payload):
        try:
            await self.partners.call(subscription, type, payload)
        except Exception:
            await self.pending.record(subscription, type, payload)

    async def repeat(self) -> None:
        for p in await self.pending.withdraw():
            await self.deliver_to(p.subscription, p.type, p.payload)
# [/book:239]
