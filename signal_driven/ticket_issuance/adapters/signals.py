from __future__ import annotations

from common.signals import EventsAsSignals
from our_cinema.ticket_issuance.application import CancelTickets, IssueTickets
from our_cinema.ticket_issuance.application.choreography import CancelAfterRefund, SuspendCpfIssuances
from signals import Cell, SignalClient


CELL = (Cell.named("ticket-issuance")
              .in_group("Sales")
              .emits("TicketsIssued", "TicketCanceled", "IssuanceRejected")
              .interested_in("IssueTickets", "PurchaseCanceled", "FraudDetected"))


async def connect() -> SignalClient:
    return await SignalClient.connect(CELL)


def receive(signals: SignalClient, issue: IssueTickets, cancel: CancelAfterRefund,
            suspend: SuspendCpfIssuances) -> None:
    signals.on("IssueTickets", lambda c: issue.execute(c.get("purchaseId"), c.get("showtimeId"), c.get("seats"),
                                                             c.correlationid))
    signals.on("PurchaseCanceled", lambda s: cancel.execute(s.get("purchaseId"), s.correlationid))
    # [book:sd_issuance_alert]
    signals.on("FraudDetected", lambda s: suspend.execute(s.get("cpf"), s.get("validUntil")))
    # [/book:sd_issuance_alert]
    signals.start()


async def build(maps, blocks):
    signals = await connect()
    events = EventsAsSignals(signals)
    receive(signals, IssueTickets(maps, events),
            CancelAfterRefund(CancelTickets(maps, events)), SuspendCpfIssuances(blocks))
    return signals
