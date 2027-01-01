from __future__ import annotations

from typing import Protocol

from . import CancelTickets, IssueTickets


class Reservations(Protocol):
    async def store(self, purchase_id: str, showtime_id: str, seats: list[str]) -> None: ...
    async def purchase(self, purchase_id: str) -> dict | None: ...


class UnknownReservation(Exception):
    temporary = True


class StoreReservation:
    def __init__(self, reservations: Reservations):
        self.reservations = reservations

    async def execute(self, purchase_id: str, showtime_id: str, seats: list[str]) -> None:
        await self.reservations.store(purchase_id, showtime_id, seats)


class IssueAfterPayment:
    def __init__(self, reservations: Reservations, issue: IssueTickets):
        self.reservations, self.issue = reservations, issue

    async def execute(self, purchase_id: str, correlation: str | None = None) -> list[str]:
        reservation = await self.reservations.purchase(purchase_id)
        if reservation is None:
            raise UnknownReservation(purchase_id)
        return await self.issue.execute(purchase_id, reservation["showtimeId"], reservation["seats"], correlation)


class Blocks(Protocol):
    async def add(self, cpf: str, valid_until: str) -> None: ...


class SuspendCpfIssuances:
    def __init__(self, blocks: Blocks):
        self.blocks = blocks

    async def execute(self, cpf: str, valid_until: str) -> None:
        await self.blocks.add(cpf, valid_until)


class CancelAfterRefund:
    def __init__(self, cancel: CancelTickets):
        self.cancel = cancel

    async def execute(self, purchase_id: str, correlation: str | None = None) -> int:
        return await self.cancel.execute(purchase_id, correlation)
