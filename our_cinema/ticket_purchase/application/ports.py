from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Protocol

from our_cinema.common.model import Money
from our_cinema.common.ports import Commands, Events, Repository  # noqa: F401

from ..model import Purchase, PurchaseProcess


@dataclass(frozen=True)
class ShowtimeForPurchase:
    id: str
    price: Money
    occupied: frozenset[str]
    rating: str = "L"


# [book:acl_contract]
class MovieManagement(Protocol):
    async def showtime(self, showtime_id: str) -> ShowtimeForPurchase | None: ...
# [/book:acl_contract]


class Purchases(Repository[Purchase], Protocol):
    async def showtime(self, showtime_id: str) -> list[Purchase]: ...
    async def cpf(self, cpf: str) -> list[Purchase]: ...


class Processes(Repository[PurchaseProcess], Protocol):
    pass


class Agenda(Protocol):
    async def schedule(self, correlation: str, purchase_id: str, em: timedelta) -> None: ...
