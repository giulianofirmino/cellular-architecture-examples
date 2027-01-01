from __future__ import annotations

import asyncio
from uuid import uuid4

from signals import Signal, SignalClient


# [book:sd_tools]
class Tools:
    def __init__(self, signals: SignalClient, questions: list[Signal] = ()):
        self.signals, self.pending = signals, {}
        self.questions = {p.type: p for p in questions}

    def definitions(self) -> list[dict]:
        produced = {p for a in self.signals.actions for p in a["produces"]}
        for type in produced | {response(t) for t in self.questions}:
            self.signals.on(type, self.complete)
        actions = [{"name": a["name"], "description": a["description"], "input_schema": a["input_schema"]}
                 for a in self.signals.actions]
        return actions + [{"name": p.type, "description": p.description, "input_schema": p.schemas[p.current]}
                        for p in self.questions.values()]

    async def call(self, name: str, input: dict, conversation: str, deadline: float = 30) -> dict:
        correlation = f"{conversation}:{uuid4().hex[:8]}"
        future = asyncio.get_running_loop().create_future()
        self.pending[correlation] = future
        create = Signal.question if name in self.questions else Signal.command
        await self.signals.emit(create(name, correlationid=correlation, data=input))
        try:
            s = await asyncio.wait_for(future, deadline)
        except asyncio.TimeoutError:
            return {"type": "WithoutReturn", "detail": f"{name} did not answer within {deadline:.0f}s"}
        finally:
            self.pending.pop(correlation, None)
        return {"type": s.type, "nature": s.kind, **s.data}

    async def complete(self, s: Signal) -> None:
        if (future := self.pending.get(s.correlationid)) and not future.done():
            future.set_result(s)

def response(question: str) -> str:
    return question.removesuffix("Question") + "Answer"
# [/book:sd_tools]
