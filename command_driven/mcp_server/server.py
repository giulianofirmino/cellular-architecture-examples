from __future__ import annotations

import os
from datetime import datetime, timezone
from uuid import uuid4

from common.boxes import command
from common.pending import pending
from common.web import Request, app, response

SOURCE = "mcp-public"
WEBHOOK = os.environ.get("MCP", "https://mcp.ourcinema.com.br") + "/callbacks/responses"
boxes = pending("boxes", "Boxes (common.boxes) over the MCP server's AMQP channel")
tasks = pending("tasks", "repository of tasks in the MCP server's database: write, get and update")
DESTINATIONS = {"exchange_showtime": ("ticket-purchase.inbound", "ExchangeShowtime")}


# [book:cd_mcp_call]
async def call_tool(params: dict) -> dict:
    box, type = DESTINATIONS[params["name"]]
    task = {"taskId": str(uuid4()), "status": "working", "ttlMs": 3_600_000, "pollIntervalMs": 2_000,
              "createdAt": datetime.now(timezone.utc).isoformat()}
    await tasks.write(task)
    await boxes.send(box, command(type, params["arguments"], task["taskId"], SOURCE,
                                       reply_to=WEBHOOK))
    return {"resultType": "task", "task": task}
# [/book:cd_mcp_call]


# [book:cd_mcp_webhook]
@app.post("/callbacks/responses")
async def on_answer(req: Request):
    m = req.json()
    t = await tasks.get(m["correlationid"])
    if t is None or t["status"] not in ("working", "input_required"):
        return response(204)
    if m["kind"] in ("event", "error"):
        t.update(status="completed", result={
            "isError": m["kind"] == "error", "structuredContent": {"type": m["type"], **m["data"]},
            "content": [{"type": "text", "text": m["data"].get("reason", m["type"])}]})
    elif m["kind"] == "question":
        t.update(status="input_required", question=m, inputRequests={m["id"]: {
            "method": "elicitation/create",
            "params": {"message": m["data"]["question"], "requestedSchema": m["data"]["schema"]}}})
    await tasks.update(t)
    return response(204)


async def update_task(params: dict) -> dict:
    t = await tasks.get(params["taskId"])
    p = t["question"]
    response_ = {**command(f"{p['type']}Answered", next(iter(params["inputResponses"].values())),
                           t["taskId"], SOURCE, reply_to=WEBHOOK), "kind": "answer", "inreplyto": p["id"]}
    await boxes.send(p["replyto"], response_)
    t.update(status="working", question=None, inputRequests=None)
    await tasks.update(t)
    return {"resultType": "complete"}
# [/book:cd_mcp_webhook]
