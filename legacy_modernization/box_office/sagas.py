from dataclasses import dataclass, field


@dataclass
class Saga:
    name: str
    steps: list[tuple[str, str]]
    compensations: dict[str, list[str]] = field(default_factory=dict)

    def next(self, event: str) -> str | None:
        expected = [e for _, e in self.steps]
        if event not in expected:
            return None
        i = expected.index(event) + 1
        return self.steps[i][0] if i < len(self.steps) else None


SALE = Saga("sale", [("CreatePurchase", "PurchaseCreated"), ("ApprovePayment", "PaymentApproved"),
                       ("IssueTickets", "TicketsIssued"), ("CompletePurchase", "PurchaseCompleted")],
             {"PaymentDeclined": ["ReleaseSeats", "CancelPurchase"]})

CANCELLATION = Saga("cancellation", [("CancelTickets", "TicketsCanceled"), ("RefundPayment", "PaymentRefunded"),
                                     ("ReleaseSeats", "SeatsReleased"), ("CancelPurchase", "PurchaseCanceled")])

SCHEDULE = Saga("schedule", [("ScheduleShowtime", "ShowtimeScheduled"), ("CreateSeatMap", "SeatMapCreated")],
                   {"SeatMapRejected": ["DiscardShowtime"]})
