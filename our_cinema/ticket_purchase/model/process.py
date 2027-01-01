from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta

from our_cinema.common.model import Aggregate

STEP_DEADLINE = timedelta(minutes=5)


@dataclass(frozen=True)
class Step:
    context: str
    command: str


# [book:rule_process]
NEXT = {
    "SeatsReserved": Step("payments", "ApprovePayment"),
    "PaymentApproved": Step("tickets", "IssueTickets"),
}
COMPENSATE = {
    "ReservationRejected": [],
    "PaymentDeclined": [],
    "IssuanceRejected": [Step("payments", "RefundPayment")],
    "DeadlineExpired": [],
}
FINAL = "TicketsIssued"
# [/book:rule_process]


@dataclass(frozen=True)
class Decision:
    steps: list[Step] = field(default_factory=list)
    confirm: bool = False
    complete: bool = False
    cancel: bool = False


@dataclass
class PurchaseProcess(Aggregate):
    id: str
    purchase_id: str
    steps: list[str] = field(default_factory=list)
    handled: set[str] = field(default_factory=set)
    closed: bool = False

    # [book:process_advance]
    def advance(self, type: str, kind: str, message_id: str | None = None) -> Decision:
        if self.closed or (message_id and message_id in self.handled):
            return Decision()
        if message_id:
            self.handled.add(message_id)
        self.steps.append(type)
        if kind == "error" or type == "DeadlineExpired":
            self.closed = True
            return Decision(steps=COMPENSATE.get(type, []), cancel=True)
        if type == FINAL:
            self.closed = True
            return Decision(complete=True)
        return Decision(steps=[NEXT[type]] if type in NEXT else [], confirm=type == "PaymentApproved")
    # [/book:process_advance]
