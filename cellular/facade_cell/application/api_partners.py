from __future__ import annotations

from typing import Protocol


class Requests(Protocol):
    async def create_purchase(self, request: dict) -> dict: ...


class Callbacks(Protocol):
    async def record(self, purchase_id: str, url: str) -> None: ...


class Read(Protocol):
    async def update(self, purchase_id: str, status: str) -> None: ...


class Notices(Protocol):
    async def purchase_updated(self, purchase_id: str, status: str, correlation: str | None) -> None: ...


# [book:facade_create]
class CreatePartnerPurchase:
    # [omit]
    def __init__(self, requests: Requests, callbacks: Callbacks):
        self.requests, self.callbacks = requests, callbacks

    # [/omit]
    async def execute(self, request: dict) -> dict:
        result = await self.requests.create_purchase(request)
        if request.get("callbackUrl"):
            await self.callbacks.record(result["id"], request["callbackUrl"])
        return result
# [/book:facade_create]


class Project:
    def __init__(self, read: Read, notices: Notices):
        self.read, self.notices = read, notices

    async def execute(self, purchase_id: str, status: str, correlation: str | None = None) -> None:
        await self.read.update(purchase_id, status)
        await self.notices.purchase_updated(purchase_id, status, correlation)
