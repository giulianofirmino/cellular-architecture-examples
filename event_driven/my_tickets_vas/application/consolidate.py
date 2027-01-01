from __future__ import annotations

from typing import Protocol


class CustomerPurchases(Protocol):
    async def add_purchase(self, customer_id: str, purchase_id: str, showtime_id: str) -> None: ...
    async def add_tickets(self, purchase_id: str, tickets: list[str]) -> None: ...
    async def customer(self, customer_id: str) -> dict: ...


class Consolidate:
    def __init__(self, purchases: CustomerPurchases):
        self.purchases = purchases

    # [book:new_vas]
    async def execute(self, event: dict) -> None:
        d = event["data"]
        if event["type"] == "PurchaseConfirmed":
            await self.purchases.add_purchase(d["customerId"], d["purchaseId"], d["showtimeId"])
        elif event["type"] == "TicketsIssued":
            await self.purchases.add_tickets(d["purchaseId"], d["tickets"])
    # [/book:new_vas]
