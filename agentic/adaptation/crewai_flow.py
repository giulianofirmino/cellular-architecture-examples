from __future__ import annotations

from pydantic import BaseModel
from agentic.models import REASONING_MODEL, para_litellm

try:
    from crewai import Agent, Crew, Task
    from crewai.flow.flow import Flow, start
    from crewai.flow.persistence import persist
except ImportError:
    from agentic._missing import Agent, Crew, Task
    Flow = type("Flow", (), {"__class_getitem__": classmethod(lambda c, _: c)})
    persist = start = lambda *a, **k: (lambda f: f)

LLM = para_litellm(REASONING_MODEL)


# [book:ad_crewai]
class Plan(BaseModel):
    action: str | None = None
    input: dict = {}
    response: str | None = None


class Conversation(BaseModel):
    id: str = ""
    question: str = ""
    awaiting: str | None = None
    result: dict | None = None


clerk = Agent(llm=LLM, role="Our Cinema clerk", goal="Resolve the customer's request",
                  backstory="Knows the exchange policies and knows when to request a showtime exchange.")

def make_plan(question: str, result: dict | None) -> Plan:
    task = Task(description=f"Request: {question}\nResult of the last action: {result}",
                  expected_output="The next action or the answer to the customer.", agent=clerk, output_pydantic=Plan)
    return Crew(agents=[clerk], tasks=[task]).kickoff().pydantic


@persist()
class ServiceFlow(Flow[Conversation]):
    def __init__(self, output, **kw):
        super().__init__(**kw)
        self.output = output

    @start()
    async def make_plan(self):
        plan = make_plan(self.state.question, self.state.result)
        if plan.action:
            self.state.awaiting = f"{self.state.id}:{plan.action}"
            await self.output.action(plan.action, plan.input, self.state.awaiting)
        else:
            self.state.awaiting = None
            await self.output.response(self.state.id, plan.response)


async def on_receive(msg: dict, output) -> None:
    if msg["kind"] == "question":
        input = {"id": msg["correlationid"], "question": msg["data"]["text"], "result": None}
    else:
        input = {"id": msg["correlationid"].rpartition(":")[0], "result": {"type": msg["type"], **msg["data"]}}
    await ServiceFlow(output).kickoff_async(inputs=input)
# [/book:ad_crewai]
