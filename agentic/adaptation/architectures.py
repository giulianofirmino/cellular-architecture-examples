from __future__ import annotations

import asyncio
from uuid import uuid4

from common.boxes import command
from common.channels import consume, publish
from common.web import app, in_background, http, response

from .base import AgentConsumer


def _response(conversation: str, text: str) -> dict:
    return {"kind": "answer", "type": "CustomerServiceAnswer", "correlationid": conversation, "data": {"text": text}}

def _deadline(correlation: str) -> dict:
    return {"id": str(uuid4()), "kind": "event", "type": "DeadlineExceeded", "correlationid": correlation, "data": {}}


# [book:ad_event_driven]
class OutputEventDriven:
    def __init__(self, endpoints: dict[str, str]):
        self.endpoints = endpoints

    async def action(self, name, input, correlation):
        await http.post(self.endpoints[name], json=input, headers={"correlationid": correlation,
                                                                     "Idempotency-Key": correlation})

    async def response(self, conversation, text):
        await publish("service.outbound", _response(conversation, text), key=conversation)

    async def deadline(self, correlation, seconds):
        await http.post("http://scheduler/reminders", json={"em": seconds, "url": "http://service/deadlines",
                                                            "message": _deadline(correlation)})

def input_event_driven(consumer: AgentConsumer, topics: list[str]):
    @app.post("/conversations/questions")
    async def ask(req):
        p = req.json()
        in_background(consumer.receive({"id": p["id"], "kind": "question", "type": "CustomerServiceQuestion",
                                             "correlationid": p["conversationId"], "data": {"text": p["text"]}}))
        return response(202)

    @app.post("/deadlines")
    async def deadline(req):
        await consumer.receive(req.json())
        return response(204)

    for t in topics:
        consume(t, consumer.receive)
# [/book:ad_event_driven]


# [book:ad_command_driven]
class OutputCommandDriven:
    def __init__(self, boxes, results, destinations: dict[str, str]):
        self.boxes, self.results, self.destinations = boxes, results, destinations

    async def action(self, name, input, correlation):
        await self.boxes.send(f"{self.destinations[name]}.inbound", command(name, input, correlation, "service",
                                                                           "service.inbound"))

    async def response(self, conversation, text):
        from command_driven.service_agent.agent import CustomerServiceAnswer
        await self.results.publish(CustomerServiceAnswer(conversation, text), conversation)

    async def deadline(self, correlation, seconds):
        await self.boxes.send("service.inbound", _deadline(correlation), delay=seconds)

def input_command_driven(consumer: AgentConsumer):
    consume("service.inbound", consumer.receive)
# [/book:ad_command_driven]


# [book:ad_message_driven]
class OutputMessageDriven:
    async def action(self, name, input, correlation):
        await publish("service.outbound", {"kind": "command", "type": name, "correlationid": correlation,
                                                "data": input})

    async def response(self, conversation, text):
        await publish("service.outbound", _response(conversation, text))

    async def deadline(self, correlation, seconds):
        await publish("service.inbound", _deadline(correlation), delay=seconds)

def input_message_driven(consumer: AgentConsumer):
    consume("service.inbound", consumer.receive)
# [/book:ad_message_driven]


# [book:ad_signal_driven]
class OutputSignalDriven:
    def __init__(self, signals, Signal):
        self.signals, self.Signal, self.on_exhaust = signals, Signal, None

    async def action(self, name, input, correlation):
        await self.signals.emit(self.Signal.command(name, correlationid=correlation, data=input))

    async def response(self, conversation, text):
        await self.signals.emit(self.Signal.answer("CustomerServiceAnswer", correlationid=conversation,
                                                   data={"text": text}))

    async def deadline(self, correlation, seconds):
        async def wait():
            await asyncio.sleep(seconds)
            await self.on_exhaust(_deadline(correlation))
        asyncio.create_task(wait())

def input_signal_driven(consumer: AgentConsumer, output: OutputSignalDriven, signals):
    output.on_exhaust = consumer.receive
    async def receive(s):
        await consumer.receive({"id": s.id, "kind": s.kind, "type": s.type,
                                  "correlationid": s.correlationid, "data": s.data})
    signals.on("CustomerServiceQuestion", receive)
    for produced in {p for a in signals.actions for p in a["produces"]}:
        signals.on(produced, receive)
# [/book:ad_signal_driven]
