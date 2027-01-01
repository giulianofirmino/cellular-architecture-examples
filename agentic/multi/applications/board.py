from __future__ import annotations

from agentic.multi.blackboard import Contribution, take, record
from common.pending import pending
from common.web import Request, app, json, response, http

BOARD = "http://board.our-cinema"
database = pending("database", "PostgreSQL pool of the board application (asyncpg)")


# [book:ag_multiapp_board]
@app.post("/tasks/take")
async def take_task(req: Request):
    m = req.json()
    task = await take(database, m["competence"], m["agent"])
    return json(dict(task)) if task else response(204)


@app.post("/tasks/{id}/result")
async def record_result(req: Request):
    m = req.json()
    task = {"id": int(req.params["id"]), "goal": m["goal"]}
    await record(database, task, Contribution(**m["contribution"]), m["agent"])
    return response(204)


@app.get("/goals/{goal}/completed")
async def completed(req: Request):
    lines = await database.fetch("SELECT competence, description, result FROM board "
                                     "WHERE goal = $1 AND status = 'completed'", req.params["goal"])
    return json([dict(x) for x in lines])
# [/book:ag_multiapp_board]


# [book:ag_multiapp_board_agent]
async def work(competence: str, agent: str, specialist) -> None:
    while (r := await http.post(f"{BOARD}/tasks/take", json={"competence": competence, "agent": agent})).status_code == 200:
        task = r.json()
        done = (await http.get(f"{BOARD}/goals/{task['goal']}/completed")).json()
        s = await specialist.ainvoke({"messages": [{"role": "user", "content":
            f"Task: {task['description']}\nAlready recorded on the board: {done}"}]})
        await http.post(f"{BOARD}/tasks/{task['id']}/result", json={
            "goal": task["goal"], "agent": agent,
            "contribution": s["structured_response"].model_dump()})
# [/book:ag_multiapp_board_agent]
