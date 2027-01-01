from __future__ import annotations

import os

try:
    from langchain.agents import create_agent
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
except ImportError:
    from agentic._missing import AsyncPostgresSaver, create_agent

from agentic.messaging import Execution, async_action
from common.channels import consume, publish
from common.web import app, in_background, http, response
from agentic.models import REASONING_MODEL

PURCHASES = os.environ.get("PURCHASES", "http://ticket-purchase")


# [book:ed_agent_conversation]
EXCHANGE = async_action("ExchangeShowtime", "Exchanges a purchase's showtime, after the customer confirms.",
                         {"type": "object", "required": ["purchaseId", "showtimeId", "seats"],
                          "properties": {"purchaseId": {"type": "string"}, "showtimeId": {"type": "string"},
                                         "seats": {"type": "array", "items": {"type": "string"}}}})

def build(memory: AsyncPostgresSaver) -> Execution:
    agent = create_agent(model=REASONING_MODEL, tools=[EXCHANGE], checkpointer=memory,
                          system_prompt="You serve Our Cinema's customers and exchange showtimes when asked.")

    async def send(action: str, input: dict, correlation: str) -> None:
        await http.post(f"{PURCHASES}/purchases/{input['purchaseId']}/exchange", json=input,
                        headers={"correlationid": correlation, "Idempotency-Key": correlation})
    return Execution(agent, send)
# [/book:ed_agent_conversation]


# [book:ed_conversation_receive]
def receive(execution: Execution):
    async def answer(conversation: str, text: str | None) -> None:
        if text:
            await publish("service.outbound", {"kind": "answer", "type": "CustomerServiceAnswer",
                                                    "correlationid": conversation, "data": {"text": text}})

    @app.post("/conversations/questions")
    async def ask(req):
        p = req.json()
        async def start():
            await answer(p["conversationId"], await execution.start(p["conversationId"], p["text"]))
        in_background(start())
        return response(202)

    @consume("ticket-purchase.outbound")
    async def on_receive(e):
        if await execution.wait(e["correlationid"]):
            conversation = e["correlationid"].rpartition(":")[0]
            await answer(conversation, await execution.resume(e["correlationid"], {"type": e["type"], **e["data"]}))
# [/book:ed_conversation_receive]
