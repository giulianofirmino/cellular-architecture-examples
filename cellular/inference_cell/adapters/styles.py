from __future__ import annotations

from dataclasses import dataclass

from common.boxes import Boxes, Senders, ResponsesToSender
from common.channels import consume, publish
from common.web import app, in_background, http, json, response
from our_cinema.common.model import DomainEvent
from signals import Signal

from ..application.risk import EvaluateRisk

SOURCE = "fraud-detection"


@dataclass(frozen=True)
class RiskCalculated(DomainEvent):
    purchase_id: str
    score: float


def request_driven(evaluate: EvaluateRisk):
    # [book:254]
    @app.post("/risk")
    async def risk(req):
        return json({"score": await evaluate.execute(req.json()["cpf"])})
    # [/book:254]

    # [book:255]
    @app.post("/risk/evaluations")
    async def evaluation(req):
        request = req.json()
        async def evaluate_and_warn():
            score = await evaluate.execute(request["cpf"])
            await http.post(request["callbackUrl"], json={"purchaseId": request["purchaseId"], "score": score})
        in_background(evaluate_and_warn())
        return response(202)
    # [/book:255]


def event_driven(evaluate: EvaluateRisk):
    # [book:256]
    @consume("ticket-purchase.outbound")
    async def on_receive(e):
        if e["type"] != "PurchaseCreated":
            return
        score = await evaluate.execute(e["data"]["cpf"])
        await publish("risk.outbound", {"kind": "event", "type": "RiskCalculated", "correlationid": e["correlationid"],
                                          "data": {"purchaseId": e["data"]["purchaseId"], "score": score}})
    # [/book:256]


def command_driven(evaluate: EvaluateRisk, channel):
    # [book:257]
    senders = Senders()
    results = ResponsesToSender(Boxes(channel), senders, SOURCE)

    @consume("risk.inbound")
    async def on_receive(cmd):
        senders.store(cmd)
        score = await evaluate.execute(cmd["data"]["cpf"])
        await results.publish(RiskCalculated(cmd["data"]["purchaseId"], score), cmd["correlationid"])
    # [/book:257]


def message_driven(evaluate: EvaluateRisk):
    # [book:258]
    @consume("risk.inbound")
    async def on_receive(cmd):
        score = await evaluate.execute(cmd["data"]["cpf"])
        await publish("risk.outbound", {"kind": "event", "type": "RiskCalculated", "correlationid": cmd["correlationid"],
                                          "data": {"purchaseId": cmd["data"]["purchaseId"], "score": score}})
    # [/book:258]


def signal_driven(evaluate: EvaluateRisk, signals):
    # [book:259]
    async def evaluate_purchase(e):
        if EvaluateRisk.suspect(await evaluate.execute(e.get("cpf"))):
            await signals.emit(Signal.alert("FraudDetected", correlationid=e.correlationid,
                                            data={"cpf": e.get("cpf"), "level": "HIGH"}))
    signals.on("PurchaseCreated", evaluate_purchase)
    # [/book:259]
