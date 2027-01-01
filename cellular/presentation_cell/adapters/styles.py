from __future__ import annotations

import os
from uuid import uuid4

from common.boxes import command
from common.channels import consume, publish
from common.web import app, http, json, response

from ..application.checkout import Buy, GetPurchase, Project

PURCHASES = os.environ.get("PURCHASES", "http://ticket-purchase")
UI_NOTIFICATIONS = os.environ.get("UI_NOTIFICATIONS", "http://ui-notifications")
SOURCE = "checkout-cell"
WEBHOOK = os.environ.get("CHECKOUT", "https://checkout.ourcinema.internal") + "/callbacks/responses"


def routes(buy: Buy, get: GetPurchase, status_purchase: int = 202):
    @app.post("/checkout")
    async def create_purchase(req):
        return json(await buy.execute(req.json()), status=status_purchase)

    @app.get("/checkout/{id}")
    async def get_purchase(req):
        return json(await get.execute(req.params["id"]))


class DomainByHttp:
    # [book:224]
    async def create_purchase(self, request):
        return (await http.post(f"{PURCHASES}/purchases", json=request)).json()

    async def purchase(self, purchase_id):
        return (await http.get(f"{PURCHASES}/purchases/{purchase_id}")).json()
    # [/book:224]


class NoticesByHttp:
    # [book:225]
    async def purchase_updated(self, purchase_id, status, correlation=None):
        await http.post(f"{UI_NOTIFICATIONS}/notifications", json={"purchaseId": purchase_id, "status": status})
    # [/book:225]


def notifier(project: Project):
    # [book:225]
    @app.post("/webhooks/purchases")
    async def purchase_return(req):
        r = req.json()
        await project.execute(r["purchaseId"], r["status"])
        return response(200)
    # [/book:225]


class NoticesInNotificationChannel:
    # [book:226]
    async def purchase_updated(self, purchase_id, status, correlation=None):
        await publish("ui-notifications.inbound", {"kind": "event", "type": "PurchaseUpdated",
                                                   "data": {"purchaseId": purchase_id, "status": status},
                                                   "correlationid": correlation})
    # [/book:226]


def projection_in_channel(project: Project, channel: str = "ticket-checkout.inbound"):
    # [book:226]
    @consume(channel)
    async def project_event(e):
        await project.execute(e["data"]["purchaseId"], e["type"], e["correlationid"])
    # [/book:226]


class RequestsByCommand:
    # [book:227]
    async def create_purchase(self, request):
        cmd = command("CreatePurchase", request, str(uuid4()), SOURCE, WEBHOOK)
        await publish("ticket-checkout.outbound", cmd)
        return {"correlationid": cmd["correlationid"]}
    # [/book:227]


class NoticesByCommand:
    # [book:227]
    async def purchase_updated(self, purchase_id, status, correlation=None):
        await publish("ticket-checkout.outbound", command("Notify", {"purchaseId": purchase_id, "status": status},
                                                    correlation, SOURCE))
    # [/book:227]


def projection_in_webhook(update: Project):
    # [book:227]
    @app.post("/callbacks/responses")
    async def on_answer(req):
        r = req.json()
        await update.execute(r["data"]["purchaseId"], r["type"], r["correlationid"])
        return response(204)
    # [/book:227]


class SingleOutput:
    # [book:228]
    async def create_purchase(self, request):
        await publish("ticket-checkout.outbound", command("ReserveSeats", request, str(uuid4()), SOURCE))
        return {}

    async def purchase_updated(self, purchase_id, status, correlation=None):
        await publish("ticket-checkout.outbound", {"kind": "event", "type": "PurchaseUpdated",
                                             "data": {"purchaseId": purchase_id, "status": status},
                                             "correlationid": correlation})
    # [/book:228]


class Signals:
    def __init__(self, signals):
        self.signals = signals

    # [book:229]
    async def create_purchase(self, request):
        await self.signals.emit(Signal.command("ReserveSeats", correlationid=str(uuid4()), data=request))
        return {}

    async def purchase_updated(self, purchase_id, status, correlation=None):
        await self.signals.emit(Signal.event("PurchaseUpdated", correlationid=correlation,
                                             data={"purchaseId": purchase_id, "status": status}))
    # [/book:229]


def projection_signals(project: Project, signals):
    # [book:229]
    for type in ("SeatsReserved", "PurchaseConfirmed", "PurchaseCanceled"):
        signals.on(type, lambda e, type=type: project.execute(e.get("purchaseId"), type, e.correlationid))
    # [/book:229]


from signals import Signal  # noqa: E402
