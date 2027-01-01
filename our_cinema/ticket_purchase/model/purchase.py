from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from our_cinema.common.model import Aggregate, Money, BusinessRule, now, new_id

from .events import (SeatsReserved, PurchaseCanceled, PurchaseCompleted, PurchaseConfirmed,
                      PurchaseCreated, PurchaseExpired, PurchaseSuspended)


class Status(str, Enum):
    CREATED = "CREATED"
    SEATS_RESERVED = "SEATS_RESERVED"
    CONFIRMED = "CONFIRMED"
    COMPLETED = "COMPLETED"
    CANCELED = "CANCELED"
    EXPIRED = "EXPIRED"
    SUSPENDED = "SUSPENDED"


CLOSED = {Status.COMPLETED, Status.CANCELED, Status.EXPIRED}


class TicketType(str, Enum):
    FULL = "FULL"
    HALF = "HALF"


@dataclass(frozen=True)
class PurchaseItem:
    amount: Money
    seat: str | None = None
    type: TicketType | None = None
    product_id: str | None = None


class SeatsUnavailable(BusinessRule):
    code = "SEATS_UNAVAILABLE"


class PurchaseCannotBeConfirmed(BusinessRule):
    code = "PURCHASE_CANNOT_BE_CONFIRMED"


# [book:camada_model]
class IndicativeRating(BusinessRule):
    code = "INDICATIVE_RATING"


def verify_rating(age: int | None, rating: str) -> None:
    if age is not None and rating != "L" and age < int(rating):
        raise IndicativeRating(f"movie for ages {rating} and up")
# [/book:camada_model]


class PurchaseClosed(BusinessRule):
    code = "PURCHASE_CLOSED"


@dataclass
class Purchase(Aggregate):
    id: str
    customer_id: str
    showtime_id: str
    cpf: str | None = None
    items: list[PurchaseItem] = field(default_factory=list)
    status: Status = Status.CREATED

    @staticmethod
    def create(customer_id: str, showtime_id: str, cpf: str | None = None, id: str | None = None) -> Purchase:
        purchase = Purchase(id=id or new_id(), customer_id=customer_id, showtime_id=showtime_id, cpf=cpf)
        purchase.record(PurchaseCreated(purchase.id, customer_id, showtime_id, cpf))
        return purchase

    @property
    def seats(self) -> list[str]:
        return [i.seat for i in self.items if i.seat]

    @property
    def amount(self) -> Money:
        return sum((i.amount for i in self.items), Money(0))

    def reserve_seats(self, seats: list[str], price: Money, halves: int = 0,
                          occupied: set[str] = frozenset()) -> SeatsReserved:
        self._in_progress()
        if self.status != Status.CREATED:
            raise SeatsUnavailable("the purchase already has reserved seats")
        if not seats or len(set(seats)) != len(seats):
            raise SeatsUnavailable("repeated or empty seats")
        if conflict := sorted(set(seats) & set(occupied)):
            raise SeatsUnavailable(f"seats already occupied: {', '.join(conflict)}")
        for n, seat in enumerate(seats):
            half = n < halves
            self.items.append(PurchaseItem(amount=price.half() if half else price, seat=seat,
                                           type=TicketType.HALF if half else TicketType.FULL))
        self.status = Status.SEATS_RESERVED
        tickets = [{"seat": i.seat, "type": i.type.value, "amount": i.amount.cents} for i in self.items]
        return self.record(SeatsReserved(self.id, self.showtime_id, list(seats), self.amount.cents, tickets))

    def confirm(self) -> PurchaseConfirmed:
        if self.status != Status.SEATS_RESERVED:
            raise PurchaseCannotBeConfirmed(f"purchase {self.id} is {self.status.value}")
        self.status = Status.CONFIRMED
        return self.record(PurchaseConfirmed(self.id, self.customer_id, self.showtime_id, self.seats,
                                               self.amount.cents))

    def complete(self) -> PurchaseCompleted:
        if self.status != Status.CONFIRMED:
            raise PurchaseCannotBeConfirmed(f"purchase {self.id} is {self.status.value}")
        self.status = Status.COMPLETED
        return self.record(PurchaseCompleted(self.id))

    def cancel(self, reason: str) -> PurchaseCanceled:
        self._in_progress()
        self.status = Status.CANCELED
        return self.record(PurchaseCanceled(self.id, self.showtime_id, self.seats, reason))

    def expire(self) -> PurchaseExpired:
        if self.status not in (Status.CREATED, Status.SEATS_RESERVED):
            raise PurchaseClosed(f"purchase {self.id} is {self.status.value}")
        self.status = Status.EXPIRED
        return self.record(PurchaseExpired(self.id, self.showtime_id, self.seats, now()))

    def suspend(self, reason: str) -> PurchaseSuspended:
        self._in_progress()
        self.status = Status.SUSPENDED
        return self.record(PurchaseSuspended(self.id, reason))

    def _in_progress(self) -> None:
        if self.status in CLOSED:
            raise PurchaseClosed(f"purchase {self.id} is {self.status.value}")

    # [book:purchase_apply]
    @staticmethod
    def rebuild(events: list[tuple[str, dict]]) -> Purchase | None:
        purchase = None
        for type, payload in events:
            purchase = Purchase.apply(purchase, type, payload)
        return purchase

    @staticmethod
    def apply(purchase: Purchase | None, type: str, d: dict) -> Purchase | None:
        match type:
            case "PurchaseCreated":
                return Purchase(id=d["purchaseId"], customer_id=d["customerId"], showtime_id=d["showtimeId"], cpf=d.get("cpf"),
                              version=1)
            case "SeatsReserved":
                purchase.items = [PurchaseItem(Money(i["amount"]), i["seat"], TicketType(i["type"]))
                                for i in d["tickets"]]
                purchase.status = Status.SEATS_RESERVED
            # [so:purchase_apply]
            # ...
            # [/so]
            # [sem:purchase_apply]
            case "PurchaseConfirmed":
                purchase.status = Status.CONFIRMED
            case "PurchaseCompleted":
                purchase.status = Status.COMPLETED
            case "PurchaseCanceled":
                purchase.status = Status.CANCELED
            case "PurchaseExpired":
                purchase.status = Status.EXPIRED
            case "PurchaseSuspended":
                purchase.status = Status.SUSPENDED
            # [/sem]
            case _:
                return purchase
        purchase.version += 1 if type != "PurchaseCreated" else 0
        return purchase
    # [/book:purchase_apply]
