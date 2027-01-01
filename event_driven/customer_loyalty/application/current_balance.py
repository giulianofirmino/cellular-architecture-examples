from __future__ import annotations

from typing import Protocol

from ..model.balance import reduce

INTERVAL_SNAPSHOT = 100


class CustomerEvents(Protocol):
    async def last_snapshot(self, customer_id: str) -> tuple[int, int] | None: ...
    async def since(self, customer_id: str, review: int) -> list[tuple[str, dict, int]]: ...
    async def write_snapshot(self, customer_id: str, balance: int, review: int) -> None: ...


class Balances(Protocol):
    async def write(self, customer_id: str, balance: int) -> None: ...


class CurrentBalance:
    def __init__(self, customers: CustomerEvents, balances: Balances):
        self.customers, self.balances = customers, balances

    # [book:event_reduction]
    async def execute(self, customer_id: str) -> int:
        snapshot = await self.customers.last_snapshot(customer_id)
        balance, review = snapshot or (0, -1)
        start = review
        for type, data, position in await self.customers.since(customer_id, review):
            balance, review = reduce(balance, type, data), position
        if review - start >= INTERVAL_SNAPSHOT:
            await self.customers.write_snapshot(customer_id, balance, review)
        await self.balances.write(customer_id, balance)
        return balance
    # [/book:event_reduction]
