from __future__ import annotations

from typing import Protocol

from signal_driven.agents.tools import Tools
from signal_driven.agents.llm import chat


class Conversations(Protocol):
    def history(self, conversation_id: str) -> list[dict]: ...
    def record(self, conversation_id: str, message: str, response: str) -> None: ...


class Policies(Protocol):
    async def restrict(self, cpf: str) -> None: ...
    async def adjust(self, alert: str, payload: dict) -> None: ...


# [book:sd_serve]
SYSTEM = ("You serve the customers of a cinema chain. To suggest movies, ask the specialist "
           "in recommendations, with the city, the date and the customer in context. Answer in English, in a few sentences.")

class Serve:
    def __init__(self, tools: Tools, conversations: Conversations):
        self.tools, self.conversations = tools, conversations

    async def execute(self, conversation_id: str, message: str) -> str:
        history = self.conversations.history(conversation_id) + [{"role": "user", "content": message}]
        text = await chat(SYSTEM, history, self.tools, conversation_id)
        self.conversations.record(conversation_id, message, text)
        return text
# [/book:sd_serve]
