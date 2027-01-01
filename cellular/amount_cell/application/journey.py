from __future__ import annotations

from typing import Protocol


class TicketPurchase(Protocol):
    async def confirm(self, purchase_id: str, payload: dict) -> dict: ...


class Read(Protocol):
    async def apply(self, type: str, payload: dict) -> None: ...
    async def purchase(self, purchase_id: str) -> dict: ...


class ConfirmPurchase:
    def __init__(self, purchases: TicketPurchase, read: Read):
        self.purchases, self.read = purchases, read

    # [book:vc1]
    async def execute(self, purchase_id: str, payload: dict) -> dict:
        result = await self.purchases.confirm(purchase_id, payload)
        await self.read.apply("PurchaseConfirmed", result)
        return await self.read.purchase(purchase_id)
    # [/book:vc1]


class Project:
    def __init__(self, read: Read):
        self.read = read

    async def execute(self, type: str, payload: dict) -> None:
        await self.read.apply(type, payload)
