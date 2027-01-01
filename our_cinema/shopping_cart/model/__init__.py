from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from our_cinema.common.model import Aggregate, Money, DomainEvent, Refusal, BusinessRule, now, new_id


class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    REFUNDED = "REFUNDED"
    HELD = "HELD"


@dataclass(frozen=True)
class PaymentTransaction:
    authorization_code: str
    data: datetime


@dataclass(frozen=True)
class PaymentApproved(DomainEvent):
    purchase_id: str
    payment_id: str
    amount: int


@dataclass(frozen=True)
class PaymentDeclined(Refusal):
    purchase_id: str
    payment_id: str
    code: str
    reason: str


@dataclass(frozen=True)
class PaymentRefunded(DomainEvent):
    purchase_id: str
    payment_id: str
    amount: int


class PaymentAlreadyFinished(BusinessRule):
    code = "PAYMENT_ALREADY_FINISHED"


class RefundNotAllowed(BusinessRule):
    code = "REFUND_NOT_ALLOWED"


@dataclass
class Payment(Aggregate):
    id: str
    purchase_id: str
    amount: Money
    form: str = "CARD"
    cpf: str | None = None
    correlation: str | None = None
    callback: str | None = None
    status: PaymentStatus = PaymentStatus.PENDING
    transaction: PaymentTransaction | None = None

    @staticmethod
    def create(purchase_id: str, amount: Money, form: str = "CARD", cpf: str | None = None,
              correlation: str | None = None, callback: str | None = None) -> Payment:
        return Payment(id=new_id(), purchase_id=purchase_id, amount=amount, form=form, cpf=cpf,
                         correlation=correlation, callback=callback)

    @property
    def approved(self) -> bool:
        return self.status == PaymentStatus.APPROVED

    def record_result(self, authorized: bool, authorization_code: str | None = None,
                            reason: str = "REJECTED_BY_EMITTER") -> DomainEvent:
        """Applies the gateway's response: approved, with the transaction, or declined (kind: error)."""
        if self.status != PaymentStatus.PENDING:
            raise PaymentAlreadyFinished(f"payment {self.id} is {self.status.value}")
        if authorized:
            self.status = PaymentStatus.APPROVED
            self.transaction = PaymentTransaction(authorization_code or "", now())
            return self.record(PaymentApproved(self.purchase_id, self.id, self.amount.cents))
        self.status = PaymentStatus.REJECTED
        return self.record(PaymentDeclined(self.purchase_id, self.id, reason, "payment not authorized"))

    def refund(self) -> PaymentRefunded:
        if self.status != PaymentStatus.APPROVED:
            raise RefundNotAllowed(f"payment {self.id} is {self.status.value}")
        self.status = PaymentStatus.REFUNDED
        return self.record(PaymentRefunded(self.purchase_id, self.id, self.amount.cents))

    def hold(self) -> None:
        if self.status == PaymentStatus.PENDING:
            self.status = PaymentStatus.HELD
