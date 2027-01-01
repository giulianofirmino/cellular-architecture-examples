from __future__ import annotations

from agentic.protocols.a2a_server import A2AServer
from common.channels import consume, publish


# [book:md_a2a_server]
async def forward(task: dict, m: dict) -> None:
    text = " ".join(p["text"] for p in m["parts"] if p["kind"] == "text")
    await publish("a2a.outbound", {"id": m["messageId"], "kind": "question", "type": "CustomerServiceQuestion",
                                    "correlationid": task["contextId"],
                                    "data": {"conversationId": task["contextId"], "text": text}})

server = A2AServer(forward)
server.publish()


@consume("a2a.inbound")
async def on_receive(msg):
    await server.on_answer(msg)
# [/book:md_a2a_server]
