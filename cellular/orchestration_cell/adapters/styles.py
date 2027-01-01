from __future__ import annotations

import os

from common.boxes import Boxes, CommandsInBoxes
from common.channels import consume, publish
from common.signals import CommandsAsSignals
from common.web import app, http, response
from our_cinema.ticket_purchase.application import DrivePurchase

URL = os.environ.get("URL", "https://purchase-saga.ourcinema.internal")
ENDPOINTS = {"payments": os.environ.get("CART", "http://shopping-cart") + "/payments",
             "tickets": os.environ.get("ISSUANCE", "http://ticket-issuance") + "/tickets",
             "purchases": os.environ.get("PURCHASES", "http://ticket-purchase") + "/purchases"}
SOURCE = "purchase-saga-cell"


class CommandsByCall:
    def __init__(self):
        self.drive: DrivePurchase | None = None

    # [book:218]
    async def send(self, destination, type, payload, correlation=None):
        r = await http.post(ENDPOINTS[destination], json={"command": type, **payload})
        result = r.json()
        await self.drive.execute(result["type"], result["kind"], payload, correlation)
    # [/book:218]


class CommandsWithCallback:
    def __init__(self, callback: str | None):
        self.callback = callback

    # [book:219]
    async def send(self, destination, type, payload, correlation=None):
        await http.post(ENDPOINTS[destination], json={"command": type, **payload,
                                                  **({"callbackUrl": self.callback} if self.callback else {})},
                        headers={"X-Correlation-Id": correlation})
    # [/book:219]


def request_driven_async(drive: DrivePurchase):
    # [book:219]
    @app.post("/webhooks/steps")
    async def step_completed(req):
        r = req.json()
        await drive.execute(r["type"], r["kind"], r["data"], req.headers["X-Correlation-Id"], r["id"])
        return response(200)
    # [/book:219]


def event_driven(drive: DrivePurchase):
    # [book:220]
    for channel in ("ticket-purchase.outbound", "shopping-cart.outbound", "ticket-issuance.outbound"):
        consume(channel, lambda e: drive.execute(e["type"], e["kind"], e["data"], e["correlationid"], e["id"]))
    # [/book:220]


def command_driven(drive_with, channel):
    # [book:221]
    drive = drive_with(CommandsInBoxes(Boxes(channel), SOURCE, "purchase-saga.inbound"))

    @consume("purchase-saga.inbound")
    async def on_receive(r):
        await drive.execute(r["type"], r["kind"], r["data"], r["correlationid"], r["id"])
    # [/book:221]


class CommandsInOutputChannel:
    # [book:222]
    async def send(self, destination, type, payload, correlation=None):
        await publish("purchase-saga.outbound", {"kind": "command", "type": type, "data": payload,
                                               "correlationid": correlation, "destination": destination})
    # [/book:222]


def message_driven(drive_with):
    # [book:222]
    drive = drive_with(CommandsInOutputChannel())

    @consume("purchase-saga.inbound")
    async def on_receive(e):
        await drive.execute(e["type"], e["kind"], e["data"], e["correlationid"], e["id"])
    # [/book:222]


def signal_driven(drive_with, signals):
    # [book:223]
    drive = drive_with(CommandsAsSignals(signals))
    for signal, type in {"SeatsReserved": "SeatsReserved", "PaymentApproved": "PaymentApproved",
                        "PaymentDeclined": "PaymentDeclined", "TicketsIssued": "TicketsIssued",
                        "IssuanceRejected": "IssuanceRejected"}.items():
        signals.on(signal, lambda e, type=type: drive.execute(type, e.kind, e.data, e.correlationid, e.id))
    # [/book:223]
