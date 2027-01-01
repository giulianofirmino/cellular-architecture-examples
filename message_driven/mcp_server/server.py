from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from common.channels import consume, publish
from common.pending import pending

tasks = pending("tasks", "repository of tasks in the MCP server's database: write, get and update")
COMMANDS = {"exchange_showtime": "ExchangeShowtime"}


# [book:md_mcp_call]
async def call_tool(params: dict) -> dict:
    task = {"taskId": str(uuid4()), "status": "working", "ttlMs": 3_600_000, "pollIntervalMs": 2_000,
              "createdAt": datetime.now(timezone.utc).isoformat()}
    await tasks.write(task)
    await publish("mcp.outbound", {"kind": "command", "type": COMMANDS[params["name"]],
                                    "correlationid": task["taskId"], "data": params["arguments"]})
    return {"resultType": "task", "task": task}
# [/book:md_mcp_call]


# [book:md_mcp_receive]
@consume("mcp.inbound")
async def on_receive(m):
    t = await tasks.get(m["correlationid"])
    if t is None or t["status"] not in ("working", "input_required"):
        return
    if m["kind"] in ("event", "error"):
        t.update(status="completed", result={
            "isError": m["kind"] == "error", "structuredContent": {"type": m["type"], **m["data"]},
            "content": [{"type": "text", "text": m["data"].get("reason", m["type"])}]})
    elif m["kind"] == "question":
        t.update(status="input_required", question=m, inputRequests={m["id"]: {
            "method": "elicitation/create",
            "params": {"message": m["data"]["question"], "requestedSchema": m["data"]["schema"]}}})
    await tasks.update(t)


async def update_task(params: dict) -> dict:
    t = await tasks.get(params["taskId"])
    p = t["question"]
    await publish("mcp.outbound", {"kind": "answer", "type": f"{p['type']}Answered", "inreplyto": p["id"],
                                    "correlationid": t["taskId"],
                                    "data": next(iter(params["inputResponses"].values()))})
    t.update(status="working", question=None, inputRequests=None)
    await tasks.update(t)
    return {"resultType": "complete"}
# [/book:md_mcp_receive]
