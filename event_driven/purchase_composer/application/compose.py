from __future__ import annotations

from typing import Protocol

from ..model.view import PARTS


class Views(Protocol):
    async def update(self, purchase_id: str, source: str, fields: dict, version: int) -> None: ...
    async def close_if_complete(self, purchase_id: str) -> bool: ...


class Compose:
    def __init__(self, views: Views):
        self.views = views

    # [book:93]
    # [book:94]
    async def execute(self, type: str, payload: dict, version: int) -> bool:
        if type not in PARTS:
            return False
        source, fields = PARTS[type]
        await self.views.update(payload["purchaseId"], source, fields(payload), version)
        # [so:94]
        # [/so]
        return await self.views.close_if_complete(payload["purchaseId"])
    # [/book:94]
    # [/book:93]
