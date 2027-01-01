from __future__ import annotations

try:
    from langchain.agents import create_agent
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
except ImportError:
    from agentic._missing import AsyncPostgresSaver, create_agent

from agentic.messaging import Execution, async_action
from common.channels import consume, publish
from agentic.models import REASONING_MODEL


# [book:md_agent]
EXCHANGE = async_action("ExchangeShowtime", "Exchanges a purchase's showtime, after the customer confirms.",
                         {"type": "object", "required": ["purchaseId", "showtimeId", "seats"],
                          "properties": {"purchaseId": {"type": "string"}, "showtimeId": {"type": "string"},
                                         "seats": {"type": "array", "items": {"type": "string"}}}})

def build(memory: AsyncPostgresSaver) -> Execution:
    agent = create_agent(model=REASONING_MODEL, tools=[EXCHANGE], checkpointer=memory,
                          system_prompt="You serve Our Cinema's customers and exchange showtimes when asked.")

    async def send(action: str, input: dict, correlation: str) -> None:
        await publish("service.outbound", {"kind": "command", "type": action,
                                                "correlationid": correlation, "data": input})
    return Execution(agent, send)


def receive(execution: Execution):
    @consume("service.inbound")
    async def on_receive(msg):
        if msg["kind"] == "question":
            conversation = msg["data"]["conversationId"]
            text = await execution.start(conversation, msg["data"]["text"])
        else:
            conversation = msg["correlationid"].rsplit(":", 1)[0]
            text = await execution.resume(msg["correlationid"], {"type": msg["type"], **msg["data"]})
        if text:
            await publish("service.outbound", {"kind": "answer", "type": "CustomerServiceAnswer",
                                                    "correlationid": conversation, "data": {"text": text}})
# [/book:md_agent]
