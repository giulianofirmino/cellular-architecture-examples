from __future__ import annotations

from typing import Protocol


class Screens(Protocol):
    def send(self, purchase_id: str, payload: dict) -> None: ...


class Warn:
    def __init__(self, screens: Screens):
        self.screens = screens

    async def execute(self, purchase_id: str, payload: dict) -> None:
        self.screens.send(purchase_id, payload)
