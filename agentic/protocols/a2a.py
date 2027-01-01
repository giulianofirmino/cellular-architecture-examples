from __future__ import annotations

from uuid import uuid4

try:
    from a2a.client import A2ACardResolver, ClientConfig, ClientFactory
    from a2a.server.agent_execution import AgentExecutor
    from a2a.server.apps import A2AStarletteApplication
    from a2a.server.request_handlers import DefaultRequestHandler
    from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
    from a2a.types import AgentCapabilities, AgentCard, AgentSkill, DataPart, Message, Part, Role, TextPart
except ImportError:
    from agentic._missing import (A2ACardResolver, A2AStarletteApplication, AgentCapabilities, AgentCard,
                                  AgentSkill, ClientConfig, ClientFactory, DataPart, DefaultRequestHandler,
                                  InMemoryTaskStore, Message, Part, Role, TaskUpdater, TextPart)
    AgentExecutor = object


# [book:ag_a2a_card]
CARD = AgentCard(
    name="Movie Recommendation", version="2.1.0", url="https://recommendation.our-cinema/a2a/",
    description="Recommends movies now showing based on the customer's taste.",
    default_input_modes=["text", "data"], default_output_modes=["data"],
    capabilities=AgentCapabilities(streaming=False),
    skills=[AgentSkill(id="recommend-movies", name="Recommend movies", tags=["movies"],
                       description="Suggests up to three movies now showing, with the reason for each suggestion.")],
)
# [/book:ag_a2a_card]


# [book:ag_a2a_message]
REQUEST = {
    "messageId": "c0f1e2d3",
    "contextId": "conversation-7f3a",
    "role": "user",
    "parts": [
        {"kind": "text", "text": "The customer liked Sand Planet and wants something similar this weekend."},
        {"kind": "data", "data": {
            "cinema": "Paulista", "days": ["2026-11-28", "2026-11-29"],
            "rating_maxima": "14", "already_watched": ["Sand Planet: Part Two"]}},
    ],
    "metadata": {"requester": "service-agent@1.4", "decision": "dec-91b2"},
}

# ...
RESPONSE = {
    "kind": "task",
    "id": "task-5521",
    "contextId": "conversation-7f3a",
    "status": {"state": "completed"},
    "artifacts": [{"name": "recommendations", "parts": [{"kind": "data", "data": {"movies": [
        {"showtime": 9001, "title": "Red Horizon", "reason": "epic science fiction, like Sand Planet"},
        {"showtime": 9017, "title": "Sands of Time", "reason": "same director of photography"},
    ]}}]}],
}
# [/book:ag_a2a_message]


# [book:ag_a2a_server]
class ExecutorRecommendation(AgentExecutor):
    def __init__(self, agent):
        self.agent = agent

    async def execute(self, context, event_queue):
        task = TaskUpdater(event_queue, context.task_id, context.context_id)
        result = await self.agent.ainvoke(
            {"messages": [{"role": "user", "content": context.get_user_input()}]},
            {"configurable": {"thread_id": context.context_id}})
        await task.add_artifact([Part(root=DataPart(data=result["structured_response"].model_dump()))],
                                  name="recommendations")
        await task.complete()

    async def cancel(self, context, event_queue):
        raise NotImplementedError


def application(agent):
    return A2AStarletteApplication(agent_card=CARD, http_handler=DefaultRequestHandler(
        agent_executor=ExecutorRecommendation(agent), task_store=InMemoryTaskStore())).build()
# [/book:ag_a2a_server]


# [book:ag_a2a_customer]
async def request_recommendation(http, conversation: str, request: str, facts: dict, decision: str) -> dict:
    card = await A2ACardResolver(http, "https://recommendation.our-cinema/a2a/").get_agent_card()
    customer = ClientFactory(ClientConfig(httpx_client=http)).create(card)
    message = Message(message_id=str(uuid4()), context_id=conversation, role=Role.user,
                       parts=[Part(root=TextPart(text=request)), Part(root=DataPart(data=facts))],
                       metadata={"requester": "service-agent@1.4", "decision": decision})
    async for task, _ in customer.send_message(message):
        return task.artifacts[0].parts[0].root.data
# [/book:ag_a2a_customer]
