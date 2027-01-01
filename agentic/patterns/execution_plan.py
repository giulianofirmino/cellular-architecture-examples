from __future__ import annotations

from typing import TypedDict

from pydantic import BaseModel
from agentic.models import PLANNING_MODEL, REASONING_MODEL

try:
    from langchain.agents import create_agent
    from langchain.chat_models import init_chat_model
    from langgraph.graph import END, START, StateGraph
except ImportError:
    from agentic._missing import END, START, StateGraph, create_agent, init_chat_model


# [book:ag_execution_plan]
class Plan(BaseModel):
    steps: list[str]


class State(TypedDict):
    goal: str
    plan: list[str]
    done: list[str]


planner = init_chat_model(PLANNING_MODEL).with_structured_output(Plan)
executor = create_agent(REASONING_MODEL, tools=[])


async def make_plan(state: State) -> dict:
    p = await planner.ainvoke(f"Plan, in short steps, how to reach: {state['goal']}. "
                                 f"Already done: {state['done']}")
    return {"plan": p.steps}


async def execute(state: State) -> dict:
    step, *rest = state["plan"]
    r = await executor.ainvoke({"messages": [{"role": "user", "content": step}]})
    return {"plan": rest, "done": state["done"] + [f"{step}: {r['messages'][-1].content}"]}


def follow(state: State) -> str:
    return "execute" if state["plan"] else END


graph = StateGraph(State)
graph.add_node("make_plan", make_plan); graph.add_node("execute", execute)
graph.add_edge(START, "make_plan"); graph.add_edge("make_plan", "execute")
graph.add_conditional_edges("execute", follow)
week_schedule = graph.compile()
# [/book:ag_execution_plan]
