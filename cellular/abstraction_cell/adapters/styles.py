from __future__ import annotations

import os

from common.boxes import Boxes, Senders, ResponsesToSender
from common.channels import consume, publish
from common.events import EventsInChannel, EventsInKafka
from common.kafka import producer
from common.signals import EventsAsSignals
from common.web import app, http, json, response
from our_cinema.shopping_cart.application import ApprovePayment, RecordResult, GatewayResponse
from our_cinema.memory import EventsInMemory

URL = os.environ.get("URL", "https://shopping-cart.ourcinema.internal")
SOURCE = "shopping-cart-cell"


def gateway_webhook(record: RecordResult):
    @app.post("/webhooks/gateway")
    async def gateway_result(req):
        r = req.json()
        await record.execute(r["paymentId"], GatewayResponse(r["status"] == "AUTHORIZED", r.get("authorization")))
        return response(200)


class EventsByCallback:
    def __init__(self, payments):
        self.payments = payments

    async def publish(self, event, correlation=None):
        p = await self.payments.por_id(event.payment_id)
        await http.post(p.callback, json={"paymentId": p.id, "status": p.status.value})


def request_driven(payments, gateway, processed):
    # [book:212]
    approve = ApprovePayment(payments, gateway, EventsInMemory(), processed)

    @app.post("/payments")
    async def approve_now(req):
        request = req.json()
        payment = await approve.execute(request["purchaseId"], request["amount"], key=req.headers["Idempotency-Key"])
        return json({"id": payment.id, "status": payment.status.value})
    # [/book:212]


def request_driven_async(payments, gateway, processed):
    # [book:213]
    events = EventsByCallback(payments)
    approve = ApprovePayment(payments, gateway, events, processed)
    gateway_webhook(RecordResult(payments, events))

    @app.post("/payments")
    async def request_payment(req):
        request = req.json()
        payment = await approve.execute(request["purchaseId"], request["amount"], key=req.headers["Idempotency-Key"],
                                           gateway_callback=f"{URL}/webhooks/gateway", callback=request["callbackUrl"])
        return json({"id": payment.id}, status=202)
    # [/book:213]


def event_driven(payments, gateway, processed):
    # [book:214]
    events = EventsInKafka(producer, "shopping-cart.outbound", SOURCE)
    gateway_webhook(RecordResult(payments, events))
    # [/book:214]
    return ApprovePayment(payments, gateway, events, processed)


def _consume_commands(approve: ApprovePayment, senders: Senders | None = None):
    @consume("shopping-cart.inbound")
    async def on_receive(cmd):
        if senders:
            senders.store(cmd)
        if cmd["type"] == "ApprovePayment":
            await approve.execute(cmd["data"]["purchaseId"], cmd["data"]["amount"], key=cmd["id"],
                                   correlation=cmd["correlationid"], gateway_callback=f"{URL}/webhooks/gateway")


def command_driven(payments, gateway, processed, channel):
    # [book:215]
    senders = Senders()
    results = ResponsesToSender(Boxes(channel), senders, SOURCE)
    _consume_commands(ApprovePayment(payments, gateway, results, processed), senders)
    gateway_webhook(RecordResult(payments, results))
    # [/book:215]


def message_driven(payments, gateway, processed):
    # [book:216]
    events = EventsInChannel(publish, "shopping-cart.outbound", SOURCE)
    _consume_commands(ApprovePayment(payments, gateway, events, processed))
    gateway_webhook(RecordResult(payments, events))
    # [/book:216]


def signal_driven(payments, gateway, processed, signals):
    # [book:217]
    events = EventsAsSignals(signals)
    approve = ApprovePayment(payments, gateway, events, processed)
    signals.on("ApprovePayment", lambda c: approve.execute(c.get("purchaseId"), c.get("amount"), key=c.id,
                                                               correlation=c.correlationid,
                                                               gateway_callback=f"{URL}/webhooks/gateway"))
    gateway_webhook(RecordResult(payments, events))
    # [/book:217]
