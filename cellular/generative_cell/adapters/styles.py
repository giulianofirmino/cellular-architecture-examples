from __future__ import annotations

from common.boxes import Boxes, Senders, ResponsesToSender, command
from common.channels import consume, publish
from common.web import app, in_background, http, json, response
from ..application.service import Serve, OfferHelp, CustomerServiceAnswer

SOURCE = "service-cell"


def request_driven(serve: Serve):
    # [book:248]
    @app.post("/service")
    async def service(req):
        m = req.json()
        return json({"response": await serve.execute(m["customerId"], m["message"])})
    # [/book:248]

    # [book:249]
    @app.post("/service/requests")
    async def async_service(req):
        m = req.json()
        async def answer():
            text = await serve.execute(m["customerId"], m["message"])
            await http.post(m["callbackUrl"], json={"conversationId": m["conversationId"], "response": text})
        in_background(answer())
        return response(202)
    # [/book:249]


def event_driven(help: OfferHelp):
    # [book:250]
    @consume("ticket-purchase.outbound")
    async def on_receive(e):
        if e["type"] != "PurchaseExpired":
            return
        text = await help.execute(e["data"])
        await http.post("http://ui-notification/messages", json={"customerId": e["data"]["customerId"], "text": text},
                        headers={"Idempotency-Key": e["id"]})
    # [/book:250]


class ToolsByCommand:
    # [book:251]
    async def reserve_seats(self, purchase_id, seats, correlation=None):
        await publish("ticket-purchase.inbound", command("ReserveSeats", {"purchaseId": purchase_id, "seats": seats},
                                                  correlation, SOURCE))
    # [/book:251]


def command_driven(serve: Serve, channel):
    # [book:251]
    senders = Senders()
    results = ResponsesToSender(Boxes(channel), senders, SOURCE)

    @consume("service.inbound")
    async def on_receive(msg):
        senders.store(msg)
        if msg["kind"] == "question":
            d = msg["data"]
            text = await serve.execute(d["customerId"], d["text"], msg["correlationid"])
            await results.publish(CustomerServiceAnswer(d["conversationId"], text), msg["correlationid"])
    # [/book:251]


def message_driven(serve: Serve):
    # [book:252]
    @consume("service.inbound")
    async def on_receive(question):
        d = question["data"]
        text = await serve.execute(d["customerId"], d["text"], question["correlationid"])
        await publish("service.outbound", {"kind": "answer", "type": "CustomerServiceAnswer",
                                                "correlationid": question["correlationid"], "data": {"text": text}})
    # [/book:252]
