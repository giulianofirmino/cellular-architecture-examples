from __future__ import annotations

from agentic.protocols.a2a_server import A2AServer
from signals import Cell, Signal, SignalClient


# [book:sd_a2a_server]
A2A_PUBLIC = (Cell.named("a2a-public")
                   .emits("CustomerServiceQuestion")
                   .interested_in("CustomerServiceAnswer"))


async def connect() -> A2AServer:
    signals = await SignalClient.connect(A2A_PUBLIC)

    async def forward(task: dict, m: dict) -> None:
        text = " ".join(p["text"] for p in m["parts"] if p["kind"] == "text")
        await signals.emit(Signal.question("CustomerServiceQuestion", correlationid=task["contextId"],
                                           data={"text": text}))

    server = A2AServer(forward)

    async def answer(s: Signal) -> None:
        await server.on_answer({"id": s.id, "kind": s.kind, "correlationid": s.correlationid, "data": s.data})
    signals.on("CustomerServiceAnswer", answer)
    signals.start()
    server.publish()
    return server
# [/book:sd_a2a_server]
