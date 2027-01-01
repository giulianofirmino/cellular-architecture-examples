from __future__ import annotations

import logging
import os

from common.resilience import CircuitBreaker
from common.web import http
from request_driven.stubs import ApprovePaymentRequest, CartStub, channel

log = logging.getLogger("ticket-purchase")
SHOPPING_CART = os.environ.get("SHOPPING_CART", "http://shopping-cart.ourcinema.internal")
PURCHASES = os.environ.get("TICKET_PURCHASE", "https://ticket-purchase.ourcinema.internal")


class PaymentUnavailable(Exception):
    ...

class GrpcCart:
    def __init__(self, token: str):
        self.stub, self.token = CartStub(channel("cart")), token

    # [book:20]
    async def approve(self, purchase_id: str, amount: int, correlation: str):
        metadata = [
            ("authorization", f"Bearer {self.token}"),
            ("x-source", "ticket-purchase-msrv"),
            ("x-correlation-id", correlation),
            ("idempotency-key", f"approve-payment-{purchase_id}"),
        ]
        return await self.stub.ApprovePayment(
            ApprovePaymentRequest(purchase_id=purchase_id, amount=amount, currency="BRL"),
            metadata=metadata, timeout=3.0)
    # [/book:20]


# [book:41]
def unavailable(request):
    raise PaymentUnavailable("Try again in a few moments")


def cart_circuit_breaker(cart: GrpcCart) -> CircuitBreaker:
    return CircuitBreaker(
        lambda request: cart.approve(**request),
        volume_min=20,
        failure_limit=0.5,
        reopen_after=30,
        fallback=unavailable,
        on_open=lambda: log.warning("Shopping Cart circuit open"),
        on_close=lambda: log.info("Shopping Cart circuit closed"),
    )
# [/book:41]


# [book:42]
def circuit_breaker_with_previous_version(v2: GrpcCart, v1: GrpcCart) -> CircuitBreaker:
    return CircuitBreaker(
        lambda request: v2.approve(**request),
        volume_min=20, failure_limit=0.5, reopen_after=30,
        fallback=lambda request: v1.approve(**request),
    )
# [/book:42]


class PaymentsByCallback:
    # [book:49]
    async def send(self, destination: str, type: str, payload: dict, correlation: str | None = None) -> None:
        # [omit]
        if type == "RefundPayment":
            await http.post(f"{SHOPPING_CART}/payments/{payload['purchaseId']}/refund",
                            headers={"Idempotency-Key": f"refund-{payload['purchaseId']}", "X-Correlation-Id": correlation})
            return
        # [/omit]
        response = await http.post(f"{SHOPPING_CART}/payments",
            headers={"Idempotency-Key": f"pay-{payload['purchaseId']}", "X-Correlation-Id": correlation},
            json={"purchaseId": payload["purchaseId"], "amount": payload["amount"],
                  "callbackUrl": f"{PURCHASES}/callbacks/payment"})
        # [omit]
        if response.status != 202:
            raise PaymentUnavailable(response.status)
        # [/omit]
    # [/book:49]


# [book:23]
async def record_webhook(configuration) -> None:
    response = await http.post(f"{SHOPPING_CART}/webhooks", json={
        "event": "PaymentApproved",
        "url": f"{PURCHASES}/webhooks/payment"})
    await configuration.save("paymentSecret", response.json()["secret"])
# [/book:23]
