from __future__ import annotations

from typing import Protocol


class Requests(Protocol):
    async def create_purchase(self, request: dict) -> dict: ...


class Read(Protocol):
    async def purchase(self, purchase_id: str) -> dict | None: ...
    async def update(self, purchase_id: str, status: str) -> None: ...


class Notices(Protocol):
    async def purchase_updated(self, purchase_id: str, status: str, correlation: str | None) -> None: ...


class Buy:
    def __init__(self, requests: Requests):
        self.requests = requests

    async def execute(self, request: dict) -> dict:
        return await self.requests.create_purchase(request)


class GetPurchase:
    def __init__(self, read: Read):
        self.read = read

    async def execute(self, purchase_id: str) -> dict | None:
        return await self.read.purchase(purchase_id)


# [book:projection_checkout]
class Project:
    # [omit]
    def __init__(self, read: Read, notices: Notices):
        self.read, self.notices = read, notices

    # [/omit]
    async def execute(self, purchase_id: str, status: str, correlation: str | None = None) -> None:
        await self.read.update(purchase_id, status)
        await self.notices.purchase_updated(purchase_id, status, correlation)
# [/book:projection_checkout]
