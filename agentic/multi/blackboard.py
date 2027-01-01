from __future__ import annotations

from typing import Literal

from pydantic import BaseModel
from agentic.models import REASONING_MODEL

try:
    from langchain.agents import create_agent
except ImportError:
    from agentic._missing import create_agent


# [book:ag_blackboard_board]
BOARD = """
CREATE TABLE IF NOT EXISTS board (
  id          BIGSERIAL PRIMARY KEY,
  goal    TEXT NOT NULL,                       -- 'premiere:sand-planet-3'
  competence TEXT NOT NULL,                       -- who can take the task
  description   TEXT NOT NULL,
  status    TEXT NOT NULL DEFAULT 'open',      -- open, in_execution, completed
  agent      TEXT,                                -- who took it
  result   TEXT,                                -- what it recorded
  created_by  TEXT NOT NULL,
  moment     TIMESTAMPTZ NOT NULL DEFAULT now())"""


async def take(database, competence: str, agent: str):
    return await database.fetchrow("""
        UPDATE board SET status = 'in_execution', agent = $2
         WHERE id = (SELECT id FROM board WHERE status = 'open' AND competence = $1
                      ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED)
        RETURNING *""", competence, agent)
# [/book:ag_blackboard_board]


# [book:ag_blackboard_agent]
class NewTask(BaseModel):
    competence: Literal["screens", "promotion", "pre_sale"]
    description: str


class Contribution(BaseModel):
    result: str
    new_tasks: list[NewTask] = []


screens = create_agent(REASONING_MODEL, tools=[],
                     response_format=Contribution,
                     system_prompt="You book the screens for Our Cinema's premieres.")


async def record(database, task, c: Contribution, agent: str) -> None:
    async with database.transaction():
        await database.execute("UPDATE board SET status = 'completed', result = $2 WHERE id = $1",
                            task["id"], c.result)
        for n in c.new_tasks:
            await database.execute("INSERT INTO board (goal, competence, description, created_by) "
                                "VALUES ($1, $2, $3, $4)", task["goal"], n.competence, n.description, agent)


async def work(database, competence: str, agent: str, specialist) -> None:
    while task := await take(database, competence, agent):
        done = await database.fetch("SELECT competence, description, result FROM board "
                                  "WHERE goal = $1 AND status = 'completed'", task["goal"])
        r = await specialist.ainvoke({"messages": [{"role": "user", "content":
            f"Task: {task['description']}\nAlready recorded on the board: {[dict(x) for x in done]}"}]})
        await record(database, task, r["structured_response"], agent)
# [/book:ag_blackboard_agent]
