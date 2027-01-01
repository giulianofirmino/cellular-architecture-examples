from __future__ import annotations

import os

from agentic.protocols.a2a_server import A2AServer
from common.boxes import command
from common.pending import pending
from common.web import Request, app, response

SOURCE = "a2a-public"
WEBHOOK = os.environ.get("A2A", "https://a2a.ourcinema.com.br") + "/callbacks/responses"
boxes = pending("boxes", "Boxes (common.boxes) over the A2A Server's AMQP channel")


# [book:cd_a2a_server]
async def forward(task: dict, m: dict) -> None:
    text = " ".join(p["text"] for p in m["parts"] if p["kind"] == "text")
    question = command("CustomerServiceQuestion", {"conversationId": task["contextId"], "text": text},
                       task["contextId"], SOURCE, reply_to=WEBHOOK)
    await boxes.send("service.inbound", {**question, "id": m["messageId"], "kind": "question"})

server = A2AServer(forward)
server.publish()


@app.post("/callbacks/responses")
async def on_answer(req: Request):
    await server.on_answer(req.json())
    return response(204)
# [/book:cd_a2a_server]
