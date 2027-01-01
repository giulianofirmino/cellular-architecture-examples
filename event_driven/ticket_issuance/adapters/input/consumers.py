from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from common.kafka import TopicPartition, consumer, producer

from our_cinema.ticket_issuance.application.choreography import CancelAfterRefund, IssueAfterPayment, StoreReservation

SOURCE = "ticket-issuance-msrv"


# [book:79]
def idempotent(processed, next):
    async def link(event):
        previous = await processed.fetch(event["id"])
        if previous:
            return previous.result
        result = await next(event)
        await processed.save(id=event["id"], result=result, em=datetime.now(timezone.utc))
        return result
    return link
# [/book:79]


class PaymentConsumer:
    def __init__(self, issue: IssueAfterPayment, cancel: CancelAfterRefund, processed):
        self.issue, self.cancel = issue, cancel
        self.chain = idempotent(processed, self.handle)

    # [book:116]
    # [book:79]
    # [so:79]
    # [/so]
    async def payment_approved(self, e):
        return await self.issue.execute(e["data"]["purchaseId"], e["correlationid"])
    # [/book:79]

    async def payment_refunded(self, e):
        return await self.cancel.execute(e["data"]["purchaseId"], e["correlationid"])

    async def handle(self, e):
        handlers = {"PaymentApproved": self.payment_approved, "PaymentRefunded": self.payment_refunded}
        handler = handlers.get(e["type"])
        if handler:
            return await handler(e)
    # [/book:116]

    # [book:84]
    # [book:116]
    async def execute(self):
        async for msg in consumer("shopping-cart.outbound", group="ticket-issuance"):
            # [sem:116]
            event = msg.value
            try:
                await self.chain(event)
            except Exception as failure:
                await divert_for_dls(msg, failure)
            # [/sem]
            # [so:116]
            await self.chain(msg.value)
            # [/so]
    # [/book:116]
    # [/book:84]


# [book:84]
async def divert_for_dls(msg, failure):
    event = msg.value
    await producer.send_and_wait("ticket-issuance.outbound.dls", key=msg.key, value={
        "specversion": "1.0",
        "kind": "failure",
        "type": f"{event['type']}NotProcessed",
        "id": str(uuid4()),
        "source": SOURCE,
        "time": datetime.now(timezone.utc).isoformat(),
        "correlationid": event["correlationid"],
        "datacontenttype": "application/json",
        "data": {
            "failureDetails": {
                "code": getattr(failure, "code", "INTERNAL_ERROR"), "message": str(failure),
                "exception": type(failure).__name__,
                "retryable": getattr(failure, "temporary", False),
                "attempts": 1,
                "origin": {"topic": msg.topic, "partition": msg.partition, "offset": msg.offset},
            },
            "originalEvent": event,
        }})
# [/book:84]


class PurchaseConsumer:
    def __init__(self, store: StoreReservation):
        self.store = store

    # [book:59]
    # [book:64]
    # [book:108]
    # [book:109]
    # [book:new_pubsub_issuance]
    async def execute(self):
        # [so:59,64,108]
        # [/so]
        purchases = consumer("ticket-purchase.outbound", group="ticket-issuance", auto_commit=False)
        async for msg in purchases:
            e = msg.value
            if e["type"] == "PurchaseCreated":
                await self.store.execute(e["data"]["purchaseId"], e["data"]["showtimeId"], e["data"]["seats"])
            # [sem:new_pubsub_issuance,59,64,108]
            await purchases.commit({TopicPartition(msg.topic, msg.partition): msg.offset + 1})
            # [/sem]
    # [/book:new_pubsub_issuance]
    # [/book:109]
    # [/book:108]
    # [/book:64]
    # [/book:59]
