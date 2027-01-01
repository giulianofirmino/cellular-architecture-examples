from __future__ import annotations

import asyncio

from common.channels import consume
from common.web import app, json_dumps, response

from ..application.warn import Warn


class SseScreens:
    # [book:235]
    def __init__(self):
        self.screens: dict[str, asyncio.Queue] = {}

        @app.get("/notifications/{purchaseId}")
        async def open(req):
            purchase_id = req.params["purchaseId"]
            queue = self.screens[purchase_id] = asyncio.Queue()
            async def events():
                try:
                    while True:
                        yield f"data: {json_dumps(await queue.get())}\n\n"
                finally:
                    self.screens.pop(purchase_id, None)
            return response(200, events(), {"Content-Type": "text/event-stream"})

    def send(self, purchase_id, payload):
        if purchase_id in self.screens:
            self.screens[purchase_id].put_nowait(payload)
    # [/book:235]


def request_driven(warn: Warn):
    # [book:236]
    @app.post("/notifications")
    async def notify(req):
        n = req.json()
        await warn.execute(n["purchaseId"], n)
        return response(200)
    # [/book:236]


def input_channel(warn: Warn):
    # [book:237]
    consume("ui-notifications.inbound", lambda n: warn.execute(n["data"]["purchaseId"], n["data"]))
    # [/book:237]


def signal_driven(warn: Warn, signals):
    # [book:238]
    signals.on("PurchaseUpdated", lambda n: warn.execute(n.get("purchaseId"), n.data))
    # [/book:238]
