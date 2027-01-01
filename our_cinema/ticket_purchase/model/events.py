from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from our_cinema.common.model import DomainEvent, Refusal


@dataclass(frozen=True)
class PurchaseCreated(DomainEvent):
    purchase_id: str
    customer_id: str
    showtime_id: str
    cpf: str | None = None


@dataclass(frozen=True)
class SeatsReserved(DomainEvent):
    purchase_id: str
    showtime_id: str
    seats: list[str]
    amount: int
    tickets: list[dict]


@dataclass(frozen=True)
class PurchaseConfirmed(DomainEvent):
    purchase_id: str
    customer_id: str
    showtime_id: str
    seats: list[str]
    amount: int


@dataclass(frozen=True)
class PurchaseCanceled(DomainEvent):
    purchase_id: str
    showtime_id: str
    seats: list[str]
    reason: str


@dataclass(frozen=True)
class PurchaseExpired(DomainEvent):
    purchase_id: str
    showtime_id: str
    seats: list[str]
    expired_at: datetime


@dataclass(frozen=True)
class PurchaseSuspended(DomainEvent):
    purchase_id: str
    reason: str


@dataclass(frozen=True)
class PurchaseCompleted(DomainEvent):
    purchase_id: str


@dataclass(frozen=True)
class ReservationRejected(Refusal):
    purchase_id: str
    code: str
    reason: str
