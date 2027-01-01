from __future__ import annotations

from typing import NotRequired

try:
    from langchain.agents import AgentState, create_agent
    from langchain.messages import ToolMessage
    from langchain.tools import ToolRuntime, tool
    from langgraph.checkpoint.memory import InMemorySaver
    from langgraph.graph import START, StateGraph
    from langgraph.types import Command
except ImportError:
    from agentic._missing import (START, AgentState, Command, InMemorySaver, StateGraph, ToolMessage, ToolRuntime,
                                  create_agent, tool)
    AgentState = dict

from agentic.single.conversation import fetch_movies
from agentic.single.tasks import available_seats, get_purchase, exchange_showtime
from agentic.models import REASONING_MODEL


# [book:ag_handoff]
class Conversation(AgentState):
    active_agent: NotRequired[str]


def transfer_to(destination: str, description: str):
    @tool(f"transfer_to_{destination}", description=description)
    def transfer(runtime: ToolRuntime) -> Command:
        notice = ToolMessage(content=f"Conversation transferred to {destination}.", tool_call_id=runtime.tool_call_id)
        return Command(goto=destination, graph=Command.PARENT,
                       update={"active_agent": destination,
                               "messages": [runtime.state["messages"][-1], notice]})
    return transfer


service = create_agent(
    model=REASONING_MODEL, state_schema=Conversation,
    tools=[fetch_movies, transfer_to("sales", "When the customer wants to buy or exchange tickets.")],
    system_prompt="You answer questions about Our Cinema's movies and showtimes.")
sales = create_agent(
    model=REASONING_MODEL, state_schema=Conversation,
    tools=[get_purchase, available_seats, exchange_showtime,
           transfer_to("service", "When the subject is neither a purchase nor an exchange.")],
    system_prompt="You resolve purchases and showtime exchanges, always confirming with the customer.")

graph = StateGraph(Conversation)
graph.add_node("service", service)
graph.add_node("sales", sales)
graph.add_conditional_edges(START, lambda c: c.get("active_agent", "service"),
                            ["service", "sales"])
conversation = graph.compile(checkpointer=InMemorySaver())
# [/book:ag_handoff]
