from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field
from agentic.models import REASONING_MODEL

try:
    from langchain.agents import create_agent
    from langchain.tools import tool
except ImportError:
    from agentic._missing import create_agent, tool


# [book:ag_decision]
class Decision(BaseModel):
    action: str = Field(description="what was decided, in one sentence")
    justification: str = Field(description="why, based on what was consulted")
    sources: list[str] = Field(description="documents, queries and tools the decision was based on")
    confidence: Literal["high", "media", "low"]
    human_review: bool = Field(description="whether a person needs to confirm before it takes effect")


class DecisionRecord(Decision):
    id: str
    agent: str
    version: str
    conversation: str
    moment: datetime
    author: Literal["agent", "person"] = "agent"
    replaces: str | None = None
    entities: list[str] = []
# [/book:ag_decision]


# [book:ag_decision_record]
class Decisions:
    def __init__(self, database, agent: str, version: str, embeddings=None):
        self.database, self.agent, self.version = database, agent, version
        self.embeddings = embeddings

    async def record(self, conversation: str, d: Decision, author: str = "agent", agent: str | None = None,
                        replaces: str | None = None, entities: list[str] | None = None) -> DecisionRecord:
        r = DecisionRecord(**d.model_dump(), id=str(uuid4()), agent=agent or self.agent, version=self.version,
                            conversation=conversation, moment=datetime.now(timezone.utc), author=author, replaces=replaces,
                            entities=entities or [])
        vector = str(await self.embeddings.aembed_query(f"{r.action}. {r.justification}")) if self.embeddings else None
        await self.database.execute(
            "INSERT INTO decisions (id, conversation, agent, author, version, action, justification, sources, confidence,"
            " human_review, replaces, entities, vector_status, moment)"
            " VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13::vector, $14)",
            r.id, r.conversation, r.agent, r.author, r.version, r.action, r.justification, json.dumps(r.sources),
            r.confidence, r.human_review, r.replaces, r.entities, vector, r.moment)
        return r

    async def fix(self, decision_id: str, person: str, action: str, justification: str) -> DecisionRecord:
        original = await self.database.fetchrow("SELECT conversation, sources, entities FROM decisions WHERE id = $1",
                                             decision_id)
        correction = Decision(action=action, justification=justification, sources=json.loads(original["sources"]),
                           confidence="high", human_review=False)
        return await self.record(original["conversation"], correction, author="person", agent=person,
                                    replaces=decision_id, entities=list(original["entities"]))
# [/book:ag_decision_record]


# [book:ag_query_decision]
class DecisionQueries:
    def __init__(self, database, embeddings):
        self.database, self.embeddings = database, embeddings

    async def conversation(self, conversation: str, until: datetime | None = None) -> list[dict]:
        return await self._fetch("conversation = $1 AND moment <= $2", conversation, until or datetime.now(timezone.utc))

    async def entity(self, entity: str) -> list[dict]:
        return await self._fetch("$1 = ANY(entities)", entity)

    async def precedents(self, status: str, k: int = 5) -> list[dict]:
        vector = await self.embeddings.aembed_query(status)
        lines = await self.database.fetch(
            "SELECT action, justification, author, agent, replaces FROM"
            " (SELECT *, vector_status <=> $1::vector AS distance FROM decisions"
            "  ORDER BY distance LIMIT $2 * 4) similar"
            " ORDER BY (author = 'person') DESC, distance LIMIT $2", str(vector), k)
        return [dict(l) for l in lines]

    async def for_review(self) -> list[dict]:
        return await self._fetch("human_review AND NOT EXISTS"
                                  " (SELECT 1 FROM decisions c WHERE c.replaces = decisions.id)")

    async def _fetch(self, filter: str, *args) -> list[dict]:
        lines = await self.database.fetch(
            f"SELECT id, action, justification, author, agent, replaces, moment FROM decisions"
            f" WHERE {filter} ORDER BY moment DESC LIMIT 20", *args)
        return [dict(l) for l in lines]
# [/book:ag_query_decision]


# [book:ag_decision_get]
def decision_tools(decision_store):
    @tool
    async def previous_decisions(conversation: str) -> list[dict]:
        return (await decision_store.get("/decisions", params={"conversation": conversation})).json()

    @tool
    async def precedents(status: str) -> list[dict]:
        return (await decision_store.get("/decisions/precedents", params={"status": status})).json()
    return [previous_decisions, precedents]


def build_agent(decision_store, tools: list):
    return create_agent(model=REASONING_MODEL, response_format=Decision,
                        tools=[*tools, *decision_tools(decision_store)],
                        system_prompt="Before deciding, check the conversation's previous decisions. Do not contradict "
                                      "a person's decision; if you disagree, ask for human review and explain why.")
# [/book:ag_decision_get]


# [book:ag_decision_notify]
@dataclass(frozen=True)
class Enrollment:
    destination: str
    entity: str | None = None
    action: str | None = None
    so_review: bool = False


class Notifications:
    def __init__(self, enrollments: list[Enrollment], channel):
        self.enrollments, self.channel = enrollments, channel

    async def warn(self, r: DecisionRecord) -> None:
        notice = {"decision": r.id, "action": r.action, "entities": r.entities, "author": r.author,
                 "review": r.human_review}
        for i in self.enrollments:
            if i.so_review and not r.human_review:
                continue
            if i.entity and i.entity not in r.entities:
                continue
            if i.action and i.action != r.action:
                continue
            await self.channel.send(i.destination, notice)
# [/book:ag_decision_notify]
