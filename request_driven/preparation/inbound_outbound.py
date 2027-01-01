from __future__ import annotations

import os

from common.channels import consume, publish
from common.web import app, http, json
from our_cinema.common.model import new_id

SOURCE = "ticket-purchase-msrv"
ISSUANCE = os.environ.get("TICKET_ISSUANCE", "http://ticket-issuance.ourcinema.internal")


def inbound_request_driven(confirm):
    # [book:inout_rd_inbound]
    @app.post("/purchases/{id}/confirmation")
    async def confirm_purchase(req):
        purchase = await confirm.execute(req.params["id"], correlation=req.headers.get("X-Correlation-Id"))
        return json({"id": purchase.id, "status": purchase.status.value})
    # [/book:inout_rd_inbound]
    return confirm_purchase


def inbound_event_driven(confirm):
    # [book:inout_ed_inbound]
    @consume("shopping-cart.outbound")
    async def to_payment_approved(e):
        if e["type"] == "PaymentApproved":
            await confirm.execute(e["data"]["purchaseId"], correlation=e["correlationid"])
    # [/book:inout_ed_inbound]
    return to_payment_approved


# [book:inout_rd_outbound]
class EventsByCall:
    async def publish(self, event, correlation=None):
        if event.type == "PurchaseConfirmed":
            await http.post(f"{ISSUANCE}/tickets", json=event.payload(),
                            headers={"X-Correlation-Id": correlation or event.purchase_id})
# [/book:inout_rd_outbound]


# [book:inout_ed_outbound]
class EventsInOutbound:
    async def publish(self, event, correlation=None):
        await publish("ticket-purchase.outbound", {
            "id": new_id(), "type": event.type, "source": SOURCE,
            "correlationid": correlation, "data": event.payload(),
        }, key=event.purchase_id)
# [/book:inout_ed_outbound]
