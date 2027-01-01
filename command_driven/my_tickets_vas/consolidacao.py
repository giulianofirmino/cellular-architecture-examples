from __future__ import annotations

import os
from uuid import uuid4

from common.boxes import Boxes, command
from common.channels import publish
from common.web import app, json, response

WEBHOOK_VAS = os.environ.get("MY_TICKETS", "https://my-tickets.ourcinema.internal") + "/callbacks/purchases"


class PurchaseRead:
    def __init__(self):
        self._purchases: dict[str, dict] = {}

    async def write(self, purchase_id: str, status: str, payload: dict) -> None:
        self._purchases[purchase_id] = {**self._purchases.get(purchase_id, {}), **payload, "status": status}

    async def fetch(self, purchase_id: str) -> dict | None:
        return self._purchases.get(purchase_id)


# [book:cd_bff_replyto_vas]
def command_routes(boxes: Boxes):
    @app.post("/purchases")
    async def create_purchase(req):
        correlation = req.headers.get("x-correlation-id") or str(uuid4())
        cmd = command("CreatePurchase", req.json(), correlation, "my-tickets-vas",
                      reply_to=WEBHOOK_VAS)
        await boxes.send("ticket-purchase.inbound", cmd)
        return json({"correlationid": cmd["correlationid"]}, status=202)
    return create_purchase
# [/book:cd_bff_replyto_vas]


def routes(read: PurchaseRead):
    # [book:cd_vas_consolida]
    @app.post("/callbacks/purchases")
    async def project(req):
        r = req.json()
        await read.write(r["data"]["purchaseId"], r["type"], r["data"])
        await publish("ui-notifications.inbound", command(
            "Notify", {"purchaseId": r["data"]["purchaseId"], "status": r["type"]},
            r["correlationid"], "my-tickets-vas"))
        return response(204)

    @app.get("/purchases/{id}")
    async def purchase(req):
        return json(await read.fetch(req.params["id"]) or {}, status=200)
    # [/book:cd_vas_consolida]
    return project, purchase
