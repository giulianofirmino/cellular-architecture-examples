from __future__ import annotations

from common.signals import EventsAsSignals
from our_cinema.shopping_cart.application import (ApprovePayment, RefundPayment, GatewayUnavailable,
                                                     HoldCpfPayments)
from signals import Cell, Signal, SignalClient


CELL = (Cell.named("shopping-cart")
              .in_group("Sales")
              .emits("PaymentApproved", "PaymentDeclined", "PaymentRefunded", "PaymentUnavailable")
              .interested_in("ApprovePayment", "RefundPayment", "FraudDetected"))


async def connect() -> SignalClient:
    return await SignalClient.connect(CELL)


def receive(signals: SignalClient, approve: ApprovePayment, refund: RefundPayment,
            hold: HoldCpfPayments) -> None:
    # [book:sd_failure]
    async def approve_payment(c: Signal) -> None:
        try:
            await approve.execute(c.get("purchaseId"), c.get("amount"), key=c.id, correlation=c.correlationid)
        except GatewayUnavailable as failure:
            await signals.emit(Signal.failure("PaymentUnavailable", correlationid=c.correlationid,
                                              data={"purchaseId": c.get("purchaseId"), "reason": str(failure)}))

    signals.on("ApprovePayment", approve_payment)
    # [/book:sd_failure]
    # [book:sd_command]
    signals.on("RefundPayment", lambda command: refund.execute(command.get("purchaseId"), command.correlationid))
    # [/book:sd_command]
    # [book:sd_cart_alert]
    signals.on("FraudDetected", lambda s: hold.execute(s.get("cpf")))
    # [/book:sd_cart_alert]
    signals.start()


async def build(payments, gateway, processed):
    signals = await connect()
    events = EventsAsSignals(signals)
    receive(signals, ApprovePayment(payments, gateway, events, processed),
            RefundPayment(payments, gateway, events), HoldCpfPayments(payments))
    return signals
