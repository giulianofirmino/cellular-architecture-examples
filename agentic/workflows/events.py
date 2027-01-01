from __future__ import annotations

from typing import Literal
from agentic.models import FAST_MODEL, without_provider

try:
    from llama_index.llms.anthropic import Anthropic
    from workflows import Workflow, step
    from workflows.events import Event, StartEvent, StopEvent
except ImportError:
    from pydantic import BaseModel as Event
    from agentic._missing import Anthropic
    StartEvent = StopEvent = Event
    Workflow = object

    def step(f):
        return f


# [book:ag_events]
class Classified(Event):
    message: str
    subject: Literal["exchange", "doubt", "complaint"]


class Answered(Event):
    response: str


class Service(Workflow):
    llm = Anthropic(model=without_provider(FAST_MODEL))

    @step
    async def classify(self, ev: StartEvent) -> Classified:
        subject = await self.llm.acomplete(f"Answer only exchange, question or complaint: {ev.message}")
        return Classified(message=ev.message, subject=str(subject).strip())

    @step
    async def answer(self, ev: Classified) -> Answered | StopEvent:
        if ev.subject == "complaint":
            return StopEvent(result={"forward": ev.message})
        r = await self.llm.acomplete(f"Answer Our Cinema's customer about {ev.subject}: {ev.message}")
        return Answered(response=str(r))

    @step
    async def finish(self, ev: Answered) -> StopEvent:
        return StopEvent(result={"response": ev.response})


async def serve(message: str) -> dict:
    return await Service(timeout=60).run(message=message)
# [/book:ag_events]
