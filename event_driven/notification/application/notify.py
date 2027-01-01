from __future__ import annotations

from typing import Protocol


class Channels(Protocol):
    async def send(self, customer_id: str, model: str, payload: dict) -> None: ...


class NotifyPurchaseConfirmed:
    def __init__(self, channels: Channels):
        self.channels = channels

    async def execute(self, customer_id: str, purchase_id: str) -> None:
        await self.channels.send(customer_id, "PurchaseConfirmed", {"purchaseId": purchase_id})
