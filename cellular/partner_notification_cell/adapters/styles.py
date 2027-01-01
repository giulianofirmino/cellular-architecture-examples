from __future__ import annotations

from common.channels import consume
from common.web import app, http, response

from ..application.deliver import Deliver


class RestPartners:
    # [book:239]
    async def call(self, subscription, type, payload):
        await http.post(subscription.url, json={"type": type, "data": payload},
                        headers={"Authorization": f"Bearer {subscription.token}"})
    # [/book:239]


def job(deliver: Deliver):
    # [book:239]
    @app.post("/deliveries/repetitions")
    async def repeat(req):
        await deliver.repeat()
        return response(200)
    # [/book:239]


def request_driven(deliver: Deliver):
    # [book:240]
    @app.post("/notifications")
    async def notify(req):
        n = req.json()
        await deliver.execute(n["type"], n["data"])
        return response(200)
    # [/book:240]


def input_channel(deliver: Deliver):
    # [book:241]
    consume("partner-notifications.inbound", lambda n: deliver.execute(n["type"], n["data"]))
    # [/book:241]


def signal_driven(deliver: Deliver, signals):
    # [book:242]
    signals.on("PurchaseUpdated", lambda n: deliver.execute(n.type, n.data))
    # [/book:242]
