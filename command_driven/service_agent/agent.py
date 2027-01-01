from __future__ import annotations

from dataclasses import dataclass

try:
    from langchain.agents import create_agent
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
except ImportError:
    from agentic._missing import AsyncPostgresSaver, create_agent

from agentic.messaging import Execution, async_action
from common.boxes import command
from common.channels import consume
from our_cinema.common.model import DomainEvent
from agentic.models import REASONING_MODEL

SOURCE = "customer-service"


@dataclass(frozen=True)
class CustomerServiceAnswer(DomainEvent):
    kind = "answer"
    conversation_id: str
    text: str


# [book:cd_agent]
EXCHANGE = async_action("ExchangeShowtime", "Exchanges a purchase's showtime, after the customer confirms.",
                         {"type": "object", "required": ["purchaseId", "showtimeId", "seats"],
                          "properties": {"purchaseId": {"type": "string"}, "showtimeId": {"type": "string"},
                                         "seats": {"type": "array", "items": {"type": "string"}}}})
DESTINATIONS = {"ExchangeShowtime": "ticket-purchase"}
RESPONSES = "service.inbound"

def build(boxes, memory: AsyncPostgresSaver) -> Execution:
    agent = create_agent(model=REASONING_MODEL, tools=[EXCHANGE], checkpointer=memory,
                          system_prompt="You serve Our Cinema's customers and exchange showtimes when asked.")

    async def send(action: str, input: dict, correlation: str) -> None:
        await boxes.send(f"{DESTINATIONS[action]}.inbound", command(action, input, correlation, SOURCE, RESPONSES))

    return Execution(agent, send)
# [/book:cd_agent]


# [book:cd_box_agent]
def receive(execution: Execution, responses, senders):
    @consume("service.inbound")
    async def receive_message(msg):
        await (result(msg) if msg["kind"] in ("event", "result", "error") else question(msg))

    async def question(msg):
        senders.store(msg)
        conversation = msg["data"]["conversationId"]
        await answer(conversation, await execution.start(conversation, msg["data"]["text"]), msg["correlationid"])

    async def result(msg):
        conversation = msg["correlationid"].rsplit(":", 1)[0]
        text = await execution.resume(msg["correlationid"], {"type": msg["type"], **msg["data"]})
        await answer(conversation, text, conversation)

    async def answer(conversation, text, correlation):
        if text:
            await responses.publish(CustomerServiceAnswer(conversation, text), correlation)
# [/book:cd_box_agent]
