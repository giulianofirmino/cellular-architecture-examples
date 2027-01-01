from __future__ import annotations

import os
from uuid import uuid4

from common.boxes import command
from common.channels import consume, publish
from common.web import app, http, json

from ..application.journey import ConfirmPurchase, Project

PURCHASES = os.environ.get("PURCHASES", "http://ticket-purchase")
SOURCE = "my-tickets"


class HttpTicketPurchase:
    # [book:vc1]
    async def confirm(self, purchase_id, payload):
        return (await http.post(f"{PURCHASES}/purchases/{purchase_id}/confirmation", json=payload)).json()
    # [/book:vc1]


def request_driven(confirm: ConfirmPurchase):
    # [book:vc1]
    @app.post("/purchases/{id}/confirmation")
    async def confirm_purchase(req):
        return json(await confirm.execute(req.params["id"], req.json()))
    # [/book:vc1]


def message_driven(project: Project):
    # [book:vc2]
    @app.post("/purchases/{id}/confirmation")
    async def confirm_purchase(req):
        correlation = req.headers.get("x-correlation-id") or str(uuid4())
        cmd = command("ConfirmPurchase", {"purchaseId": req.params["id"], **req.json()}, correlation, SOURCE)
        await publish("my-tickets.outbound", cmd)
        return json({"correlationid": correlation}, status=202)

    consume("my-tickets.inbound", lambda e: project.execute(e["type"], e["data"]))
    # [/book:vc2]
