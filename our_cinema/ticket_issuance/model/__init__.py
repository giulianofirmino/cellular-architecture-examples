from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum

from our_cinema.common.model import Aggregate, DomainEvent, Refusal, BusinessRule


class TicketStatus(str, Enum):
    ISSUED = "ISSUED"
    CANCELED = "CANCELED"
    SUSPENDED = "SUSPENDED"


@dataclass
class Ticket:
    code: str
    purchase_id: str
    showtime_id: str
    seat: str
    status: TicketStatus = TicketStatus.ISSUED


@dataclass(frozen=True)
class TicketsIssued(DomainEvent):
    purchase_id: str
    showtime_id: str
    tickets: list[str]
    seats: list[str]


@dataclass(frozen=True)
class TicketCanceled(DomainEvent):
    purchase_id: str
    code: str
    seat: str


@dataclass(frozen=True)
class IssuanceRejected(Refusal):
    purchase_id: str
    code: str
    message: str


class SeatsAlreadyIssued(BusinessRule):
    code = "SEATS_UNAVAILABLE"


def ticket_code(showtime_id: str, seat: str, purchase_id: str) -> str:
    return hashlib.sha256(f"{showtime_id}:{seat}:{purchase_id}".encode()).hexdigest()[:16]


@dataclass
class IssuanceMap(Aggregate):
    id: str
    tickets: dict[str, Ticket] = field(default_factory=dict)

    def issue(self, purchase_id: str, seats: list[str]) -> TicketsIssued:
        if ja := [a for a in seats if a in self.tickets and self.tickets[a].purchase_id != purchase_id
                  and self.tickets[a].status != TicketStatus.CANCELED]:
            raise SeatsAlreadyIssued(f"seats {' and '.join(ja)} of showtime {self.id} have already been issued")
        codes = []
        for seat in seats:
            current = self.tickets.get(seat)
            if current is None or current.purchase_id != purchase_id or current.status == TicketStatus.CANCELED:
                self.tickets[seat] = Ticket(ticket_code(self.id, seat, purchase_id),
                                                   purchase_id, self.id, seat)
            codes.append(self.tickets[seat].code)
        return self.record(TicketsIssued(purchase_id, self.id, codes, list(seats)))

    def cancel_purchase(self, purchase_id: str) -> list[TicketCanceled]:
        canceled = []
        for i in self.tickets.values():
            if i.purchase_id == purchase_id and i.status == TicketStatus.ISSUED:
                i.status = TicketStatus.CANCELED
                canceled.append(self.record(TicketCanceled(purchase_id, i.code, i.seat)))
        return canceled

    def purchase(self, purchase_id: str) -> list[Ticket]:
        return [i for i in self.tickets.values() if i.purchase_id == purchase_id]
