from __future__ import annotations

from common.signals import CommandsAsSignals, EventsAsSignals
from our_cinema.ticket_purchase.application import (CancelPurchase, CompletePurchase, DrivePurchase,
                                                     ConfirmPurchase, GetPurchase, SuspendCpfPurchases)
from signals import Cell, Signal, SignalClient

RESULTS = ("PaymentApproved", "PaymentDeclined", "PaymentUnavailable", "TicketsIssued", "IssuanceRejected")


# [book:sd_executor]
CELL = (Cell.named("ticket-purchase")
              .in_group("Sales")
              .interested_in("CancelPurchase", "GetPurchaseStatus"))
# [/book:sd_executor]
CELL = (CELL
              .emits("PurchaseCreated", "SeatsReserved", "PurchaseConfirmed", "PurchaseCompleted", "PurchaseCanceled",
                     "ApprovePayment", "IssueTickets", "RefundPayment", "PurchaseStatus")
              .interested_in(*RESULTS, "FraudDetected"))


async def connect() -> SignalClient:
    return await SignalClient.connect(CELL)


def receive(signals: SignalClient, drive: DrivePurchase, cancel: CancelPurchase,
            get: GetPurchase, suspend: SuspendCpfPurchases) -> None:
    for type in RESULTS:
        signals.on(type, lambda s, type=type: drive.execute(type, s.kind, s.data, s.correlationid, s.id))
    signals.on("CancelPurchase", lambda c: cancel.execute(c.get("purchaseId"), c.get("reason"), c.correlationid))

    # [book:sd_result]
    async def get_status(c: Signal) -> None:
        purchase = await get.execute(c.get("purchaseId"))
        await signals.emit(Signal.result("PurchaseStatus", correlationid=c.correlationid,
                                         data={"purchaseId": c.get("purchaseId"), "status": purchase.status.value}))

    signals.on("GetPurchaseStatus", get_status)
    # [/book:sd_result]
    # [book:sd_purchase_alert]
    signals.on("FraudDetected", lambda s: suspend.execute(s.get("cpf"), s.correlationid))
    # [/book:sd_purchase_alert]
    signals.start()


async def build(purchases, processes, agenda):
    signals = await connect()
    events = EventsAsSignals(signals)
    cancel = CancelPurchase(purchases, events)
    drive = DrivePurchase(processes, purchases, CommandsAsSignals(signals), agenda,
                              ConfirmPurchase(purchases, events), CompletePurchase(purchases, events), cancel)
    receive(signals, drive, cancel, GetPurchase(purchases), SuspendCpfPurchases(purchases, events))
    return signals
