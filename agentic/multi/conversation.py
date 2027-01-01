from __future__ import annotations

from agentic.models import REASONING_MODEL, without_provider

try:
    from autogen_agentchat.agents import AssistantAgent
    from autogen_agentchat.conditions import MaxMessageTermination, TextMentionTermination
    from autogen_agentchat.teams import RoundRobinGroupChat
    from autogen_ext.models.anthropic import AnthropicChatCompletionClient
except ImportError:
    from agentic._missing import (AnthropicChatCompletionClient, AssistantAgent, MaxMessageTermination,
                                  RoundRobinGroupChat, TextMentionTermination)


# [book:ag_agent_conversation]
model = AnthropicChatCompletionClient(model=without_provider(REASONING_MODEL))

scheduler = AssistantAgent("scheduler", model_client=model, system_message=(
    "You propose Our Cinema's weekly schedule: movies, screens and times. "
    "Adjust the proposal to each constraint the operation points out."))

operation = AssistantAgent("operation", model_client=model, system_message=(
    "You know Our Cinema's screens, the cleaning between showtimes and the staff. "
    "Point out each constraint the proposal violates. When there are none, answer APPROVED."))

team = RoundRobinGroupChat([scheduler, operation],
                             termination_condition=TextMentionTermination("APPROVED") | MaxMessageTermination(12))


async def build_grade(week: str) -> str:
    result = await team.run(task=f"Build the weekly schedule for {week}.")
    return result.messages[-2].content
# [/book:ag_agent_conversation]
