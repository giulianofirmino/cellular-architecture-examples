from __future__ import annotations

from datetime import datetime, timezone
from typing import Protocol

from ..model.purchase_in_screen import PROCESSING, STATUS


class Read(Protocol):
    async def write(self, purchase_id: str, status: str, updated_at: str) -> None: ...
    async def purchase(self, purchase_id: str) -> dict | None: ...


class TicketPurchase(Protocol):
    async def create(self, request: dict) -> dict: ...


class Buy:
    def __init__(self, purchases: TicketPurchase, read: Read):
        self.purchases, self.read = purchases, read

    # [book:new_bff_buy]
    async def execute(self, request: dict) -> dict:
        purchase = await self.purchases.create(request)
        await self.read.write(purchase["id"], PROCESSING, datetime.now(timezone.utc).isoformat())
        return {"id": purchase["id"], "status": PROCESSING}
    # [/book:new_bff_buy]


class Follow:
    def __init__(self, read: Read):
        self.read = read

    async def execute(self, purchase_id: str) -> dict | None:
        return await self.read.purchase(purchase_id)


class Project:
    def __init__(self, read: Read):
        self.read = read

    # [book:new_bff_projection]
    async def execute(self, event: dict) -> None:
        if event["type"] in STATUS:
            await self.read.write(event["data"]["purchaseId"], STATUS[event["type"]], event["time"])
    # [/book:new_bff_projection]
