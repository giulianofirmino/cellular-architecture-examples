from __future__ import annotations

from pydantic import BaseModel
from agentic.models import REASONING_MODEL

try:
    from langchain.agents import create_agent
    from langchain.chat_models import init_chat_model
except ImportError:
    from agentic._missing import create_agent, init_chat_model


# [book:ag_reflexion]
class Evaluation(BaseModel):
    approved: bool
    lesson: str


agent = create_agent(REASONING_MODEL, tools=[])
evaluator = init_chat_model(REASONING_MODEL).with_structured_output(Evaluation)


async def build_promotion(request: str, attempts: int = 3) -> str:
    lessons: list[str] = []
    for _ in range(attempts):
        r = await agent.ainvoke({"messages": [{"role": "user", "content":
            f"{request}\nLessons from previous attempts: {lessons}"}]})
        proposal = r["messages"][-1].content
        a = await evaluator.ainvoke(f"Does the promotion respect the minimum margin and the pricing policy? {proposal}")
        if a.approved:
            return proposal
        lessons.append(a.lesson)
    raise RuntimeError(f"no approved proposal; lessons: {lessons}")
# [/book:ag_reflexion]
