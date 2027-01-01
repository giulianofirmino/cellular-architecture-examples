from __future__ import annotations

import os

from agentic.protocols.a2a_server import A2AServer
from common.channels import consume
from common.web import http

AGENT = os.environ.get("AGENT", "http://service-agent")


# [book:ed_a2a_server]
async def forward(task: dict, m: dict) -> None:
    text = " ".join(p["text"] for p in m["parts"] if p["kind"] == "text")
    await http.post(f"{AGENT}/conversations/questions", json={"conversationId": task["contextId"], "text": text},
                    headers={"Idempotency-Key": m["messageId"]})

server = A2AServer(forward)
server.publish()


@consume("service.outbound")
async def on_receive(msg):
    await server.on_answer(msg)
# [/book:ed_a2a_server]
