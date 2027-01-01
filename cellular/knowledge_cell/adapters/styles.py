from __future__ import annotations

from dataclasses import dataclass

from common.boxes import Boxes, Senders, ResponsesToSender
from common.channels import consume, publish
from common.web import app, in_background, http, json, response
from our_cinema.common.model import DomainEvent
from signals import Signal

from ..application.knowledge import Fetch, Index

SOURCE = "base-synopses-cell"


@dataclass(frozen=True)
class DocumentIndexed(DomainEvent):
    movie_id: str


@dataclass(frozen=True)
class KnowledgeResponse(DomainEvent):
    kind = "answer"
    conversation_id: str
    passages: list


def request_driven(index: Index, fetch: Fetch):
    # [book:260]
    @app.post("/documents")
    async def document(req):
        doc = req.json()
        async def index_and_warn():
            await index.execute(doc["id"], doc["text"])
            await http.post(doc["callbackUrl"], json={"id": doc["id"], "status": "INDEXED"})
        in_background(index_and_warn())
        return response(202)

    @app.get("/knowledge")
    async def knowledge(req):
        return json(await fetch.execute(req.query["question"]))
    # [/book:260]


def event_driven(index: Index):
    # [book:261]
    @consume("movie-management.outbound")
    async def on_receive(e):
        if e["type"] in ("MovieRegistered", "SynopsisChanged"):
            await index.execute(e["data"]["movieId"], e["data"]["synopsis"])
    # [/book:261]


def command_driven(index: Index, fetch: Fetch, channel):
    # [book:262]
    senders = Senders()
    results = ResponsesToSender(Boxes(channel), senders, SOURCE)

    @consume("knowledge.inbound")
    async def on_receive(cmd):
        senders.store(cmd)
        d, c = cmd["data"], cmd["correlationid"]
        if cmd["type"] == "IndexDocument":
            await index.execute(d["id"], d["text"])
            await results.publish(DocumentIndexed(d["id"]), c)
        elif cmd["kind"] == "question":
            await results.publish(KnowledgeResponse(c, await fetch.execute(d["question"])), c)
    # [/book:262]


def message_driven(index: Index):
    # [book:263]
    @consume("knowledge.inbound")
    async def on_receive(cmd):
        if cmd["type"] == "IndexDocument":
            await index.execute(cmd["data"]["id"], cmd["data"]["text"])
            await publish("knowledge.outbound", {"kind": "event", "type": "DocumentIndexed",
                                                     "correlationid": cmd["correlationid"], "data": {"id": cmd["data"]["id"]}})
    # [/book:263]


def signal_driven(index: Index, fetch: Fetch, signals):
    # [book:264]
    signals.on("SynopsisChanged", lambda e: index.execute(e.get("movieId"), e.get("synopsis")))

    async def answer(p):
        await signals.emit(Signal.answer("KnowledgeResponse", correlationid=p.correlationid,
                                         data={"passages": await fetch.execute(p.get("question"))}))
    signals.on("KnowledgeQuestion", answer)
    # [/book:264]
