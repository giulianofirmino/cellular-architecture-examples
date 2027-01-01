from __future__ import annotations

import os
from uuid import uuid4

from common.boxes import command
from common.channels import consume, publish
from common.web import app, http, json, response

from ..application.api_partners import CreatePartnerPurchase, Project

PURCHASES = os.environ.get("PURCHASES", "http://ticket-purchase")
SOURCE = "api-partners-cell"
WEBHOOK = os.environ.get("API_PARTNERS", "https://api-partners.ourcinema.internal") + "/callbacks/responses"


def routes(create: CreatePartnerPurchase, status: int):
    # [book:243]
    # [book:244]
    # [book:245]
    # [book:246]
    # [book:247]
    @app.post("/v1/purchases")
    async def create_purchase(req):
        return json(await create.execute(req.json()), status=status)
    # [/book:247]
    # [/book:246]
    # [/book:245]
    # [/book:244]
    # [/book:243]


class RequestsByHttp:
    # [book:243]
    # [book:244]
    async def create_purchase(self, request):
        return (await http.post(f"{PURCHASES}/purchases", json=request)).json()
    # [/book:244]
    # [/book:243]


class RequestsByCommand:
    # [book:245]
    async def create_purchase(self, request):
        cmd = command("CreatePurchase", request, str(uuid4()), SOURCE, WEBHOOK)
        await publish("partners.outbound", cmd)
        return {"id": cmd["correlationid"]}
    # [/book:245]


class RequestsInOutputChannel:
    # [book:246]
    async def create_purchase(self, request):
        cmd = command("ReserveSeats", request, str(uuid4()), SOURCE)
        await publish("partners.outbound", cmd)
        return {"id": request["purchaseId"]}
    # [/book:246]


class RequestsAsSignals:
    def __init__(self, signals):
        self.signals = signals

    # [book:247]
    async def create_purchase(self, request):
        await self.signals.emit(Signal.command("ReserveSeats", correlationid=str(uuid4()), data=request))
        return {"id": request["purchaseId"]}
    # [/book:247]


class NoticesInChannel:
    def __init__(self, as_command: bool):
        self.as_command = as_command

    # [book:244]
    # [book:245]
    async def purchase_updated(self, purchase_id, status, correlation=None):
        payload = {"purchaseId": purchase_id, "status": status}
        message = (command("Notify", payload, correlation, SOURCE) if self.as_command
                    else {"kind": "event", "type": "PurchaseUpdated", "data": payload, "correlationid": correlation})
        await publish("partner-notifications.inbound", message)
    # [/book:245]
    # [/book:244]


def projection(project: Project):
    # [book:244]
    @consume("partners.inbound")
    async def project_event(e):
        await project.execute(e["data"]["purchaseId"], e["type"], e["correlationid"])
    # [/book:244]


def projection_in_webhook(update: Project):
    # [book:245]
    @app.post("/callbacks/responses")
    async def on_answer(req):
        r = req.json()
        await update.execute(r["data"]["purchaseId"], r["type"], r["correlationid"])
        return response(204)
    # [/book:245]


from signals import Signal  # noqa: E402
