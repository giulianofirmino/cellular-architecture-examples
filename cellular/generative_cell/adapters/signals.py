from __future__ import annotations

from typing import Protocol

from signals import Signal

from ..application.service import Serve


class Context(Protocol):
    async def add(self, conversation: str, passages: list) -> None: ...
    async def de(self, conversation: str) -> dict: ...


class Policies(Protocol):
    async def adjust(self, conversation: str, score: float) -> None: ...
    async def restrict(self, cpf: str) -> None: ...


def receive(signals, serve: Serve, context: Context, policies: Policies):
    # [book:253]
    async def on_receive_message(m):
        conversation = m.correlationid
        await signals.emit(Signal.question("KnowledgeQuestion", correlationid=conversation,
                                           data={"question": m.get("text")}))
        await signals.emit(Signal.question("MovieRecommendationQuestion", correlationid=conversation,
                                           data={"customerId": m.get("customerId")}))

    async def on_receive_recommendation(r):
        passages = (await context.de(r.correlationid)).get("passages")
        text = await serve.execute(r.get("customerId"), str(r.get("suggestions")), r.correlationid, passages)
        await signals.emit(Signal.answer("CustomerServiceAnswer", correlationid=r.correlationid,
                                         data={"text": text}))

    signals.on("CustomerServiceQuestion", on_receive_message)
    signals.on("KnowledgeResponse", lambda r: context.add(r.correlationid, r.get("passages")))
    signals.on("MovieRecommendationAnswer", on_receive_recommendation)
    signals.on("FraudDetectionResponse", lambda r: policies.adjust(r.correlationid, r.get("score")))
    signals.on("FraudDetected", lambda a: policies.restrict(a.get("cpf")))
    # [/book:253]


class ToolsAsSignals:
    def __init__(self, signals):
        self.signals = signals

    async def reserve_seats(self, purchase_id, seats, correlation=None):
        await self.signals.emit(Signal.command("ReserveSeats", correlationid=correlation,
                                               data={"purchaseId": purchase_id, "seats": seats}))
