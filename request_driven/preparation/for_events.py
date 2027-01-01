from __future__ import annotations

from common.channels import consume, publish
from our_cinema.common.model import new_id

SOURCE = "ticket-purchase-msrv"


# [book:rd_prep_ed_command]
class EventsInTopic:
    async def publish(self, event, correlation=None):
        await publish("ticket-purchase.outbound", {
            "id": new_id(), "type": event.type, "source": SOURCE,
            "correlationid": correlation, "data": event.payload(),
        }, key=event.purchase_id)
# [/book:rd_prep_ed_command]


def handler_payments(drive, processed):
    # [book:rd_prep_ed_handler]
    @consume("shopping-cart.outbound")
    async def to_payment(e):
        if e["type"] not in ("PaymentApproved", "PaymentDeclined"):
            return
        if await processed.already_processed(e["id"]):
            return
        await drive.execute(e["type"], "event" if e["type"] == "PaymentApproved" else "error",
                                e["data"], correlation=e["correlationid"], message_id=e["id"])
        await processed.record(e["id"])
    # [/book:rd_prep_ed_handler]
    return to_payment
