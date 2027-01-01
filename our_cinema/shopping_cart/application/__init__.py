from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Protocol

from our_cinema.common.model import Money, BusinessRule
from our_cinema.common.ports import Events, Repository

from ..model import Payment


@dataclass(frozen=True)
class GatewayResponse:
    authorized: bool
    authorization_code: str | None = None
    reason: str = "REJECTED_BY_EMITTER"


class GatewayUnavailable(Exception):
    ...

class PaymentGateway(Protocol):
    async def charge_now(self, payment: Payment, idempotency_key: str) -> GatewayResponse: ...
    async def charge(self, payment: Payment, callback: str, idempotency_key: str) -> None: ...
    async def refund(self, payment: Payment) -> None: ...


class Payments(Repository[Payment], Protocol):
    async def purchase(self, purchase_id: str) -> Payment | None: ...
    async def cpf_pending(self, cpf: str) -> list[Payment]: ...


class Processed(Protocol):
    async def exists(self, key: str) -> bool: ...
    async def record(self, key: str, expires_at: timedelta) -> None: ...


DEDUPLICATION_WINDOW = timedelta(days=7)


# [book:approve_payment]
class ApprovePayment:
    # [omit]
    def __init__(self, payments: Payments, gateway: PaymentGateway, events: Events,
                 processed: Processed):
        self.payments, self.gateway, self.events, self.processed = payments, gateway, events, processed

    # [/omit]
    async def execute(self, purchase_id: str, amount: int, key: str, correlation: str | None = None,
                       cpf: str | None = None, gateway_callback: str | None = None,
                       callback: str | None = None) -> Payment:
        if await self.processed.exists(key):
            return await self.payments.purchase(purchase_id)
        payment = Payment.create(purchase_id, Money(amount), cpf=cpf, correlation=correlation, callback=callback)
        await self.payments.save(payment)
        if gateway_callback:
            await self.gateway.charge(payment, gateway_callback, idempotency_key=key)
        else:
            response = await self.gateway.charge_now(payment, idempotency_key=key)
            payment = await RecordResult(self.payments, self.events).apply(payment, response)
        await self.processed.record(key, expires_at=DEDUPLICATION_WINDOW)
        return payment
# [/book:approve_payment]


class RecordResult:
    def __init__(self, payments: Payments, events: Events):
        self.payments, self.events = payments, events

    async def execute(self, payment_id: str, response: GatewayResponse) -> Payment:
        return await self.apply(await self.payments.por_id(payment_id), response)

    async def apply(self, payment: Payment, response: GatewayResponse) -> Payment:
        event = payment.record_result(response.authorized, response.authorization_code, response.reason)
        await self.payments.save(payment)
        payment.withdraw_events()
        await self.events.publish(event, payment.correlation)
        return payment


class RefundPayment:
    def __init__(self, payments: Payments, gateway: PaymentGateway, events: Events):
        self.payments, self.gateway, self.events = payments, gateway, events

    async def execute(self, purchase_id: str, correlation: str | None = None) -> Payment | None:
        payment = await self.payments.purchase(purchase_id)
        if payment is None or payment.status.value == "REFUNDED":
            return payment
        event = payment.refund()
        await self.gateway.refund(payment)
        await self.payments.save(payment)
        payment.withdraw_events()
        await self.events.publish(event, correlation)
        return payment


class HoldCpfPayments:
    def __init__(self, payments: Payments):
        self.payments = payments

    async def execute(self, cpf: str) -> int:
        held = 0
        for payment in await self.payments.cpf_pending(cpf):
            payment.hold()
            await self.payments.save(payment)
            held += 1
        return held


__all__ = ["ApprovePayment", "RefundPayment", "PaymentGateway", "GatewayUnavailable", "Payments", "Processed",
           "RecordResult", "BusinessRule", "HoldCpfPayments", "GatewayResponse"]
