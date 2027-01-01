from __future__ import annotations

from common.kafka import consumer

from ...application.notify import NotifyPurchaseConfirmed


# [book:108]
# [book:new_pubsub_notification]
async def execute(notify: NotifyPurchaseConfirmed):
    async for msg in consumer("ticket-purchase.outbound", group="notification"):
        e = msg.value
        if e["type"] == "PurchaseConfirmed":
            await notify.execute(e["data"]["customerId"], e["data"]["purchaseId"])
# [/book:new_pubsub_notification]
# [/book:108]
