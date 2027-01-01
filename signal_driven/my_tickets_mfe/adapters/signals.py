from __future__ import annotations

from signals import Cell, Signal, SignalClient

# [book:sd_action]
CANCEL_PURCHASE = Signal(
    "CancelPurchase",
    "Cancels a purchase not yet used and refunds the payment.",
    schemas={"V1": {"type": "object", "required": ["purchaseId", "reason"],
                    "properties": {"purchaseId": {"type": "string"}, "reason": {"type": "string"}}}},
    produces=("PurchaseCanceled", "CancellationRejected"),
    contextgroup="Sales")
# [omit]
GET_PURCHASE_STATUS = Signal(
    "GetPurchaseStatus",
    "Looks up the status of a purchase: payment, tickets and cancellation.",
    schemas={"V1": {"type": "object", "required": ["purchaseId"], "properties": {"purchaseId": {"type": "string"}}}},
    produces=("PurchaseStatus",),
    contextgroup="Sales")
# [/omit]


async def connect() -> SignalClient:
    return await SignalClient.connect(
        Cell.named("my-tickets")
            .emits(CANCEL_PURCHASE, GET_PURCHASE_STATUS)
            .interested_in("PurchaseCanceled", "CancellationRejected", "PurchaseStatus"))
# [/book:sd_action]
