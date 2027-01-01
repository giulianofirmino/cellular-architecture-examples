from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from our_cinema.common.model import DomainEvent


@dataclass(frozen=True)
class CustomerServiceAnswer(DomainEvent):
    kind = "answer"
    conversation_id: str
    text: str


class Llm(Protocol):
    async def answer(self, memory: list, message: str, passages: list | None = None) -> dict: ...
    async def draft(self, goal: str, purchase: dict) -> str: ...


class Memories(Protocol):
    async def de(self, customer_id: str) -> list: ...
    async def record(self, customer_id: str, message: str, response: str) -> None: ...


class Tools(Protocol):
    async def reserve_seats(self, purchase_id: str, seats: list[str], correlation: str | None) -> None: ...


# [book:248]
# [book:251]
# [book:252]
class Serve:
    # [omit]
    def __init__(self, llm: Llm, memories: Memories, tools: Tools | None = None):
        self.llm, self.memories, self.tools = llm, memories, tools

    # [/omit]
    async def execute(self, customer_id: str, message: str, correlation: str | None = None,
                       passages: list | None = None) -> str:
        memory = await self.memories.de(customer_id)
        response = await self.llm.answer(memory=memory, message=message, passages=passages)
        await self.memories.record(customer_id, message, response["text"])
        if response.get("reserve") and self.tools:
            await self.tools.reserve_seats(**response["reserve"], correlation=correlation)
        return response["text"]
# [/book:252]
# [/book:251]
# [/book:248]


class OfferHelp:
    def __init__(self, llm: Llm):
        self.llm = llm

    # [book:250]
    async def execute(self, purchase: dict) -> str:
        return await self.llm.draft(goal="offer help to complete the purchase", purchase=purchase)
    # [/book:250]
