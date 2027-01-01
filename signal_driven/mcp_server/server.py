from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from common.pending import pending
from signals import Cell, Signal, SignalClient

tasks = pending("tasks", "repository of tasks in the MCP server's database: write, get and update")
warn = pending("warn", "sends notifications/tools/list_changed to the open MCP sessions")


# [book:sd_mcp_cell]
MCP_PUBLIC = (Cell.named("mcp-public")
                   .interested_in("*", context_group="Public", kind="command"))


async def connect() -> SignalClient:
    signals = await SignalClient.connect(MCP_PUBLIC)
    for produced in {p for a in signals.actions for p in a["produces"]}:
        signals.on(produced, complete)
    signals.start()
    return signals


def list_tools(signals: SignalClient) -> dict:
    return {"tools": [{"name": a["name"], "description": a["description"], "inputSchema": a["input_schema"]}
                      for a in signals.actions]}
# [/book:sd_mcp_cell]


# [book:sd_mcp_call]
async def call_tool(signals: SignalClient, params: dict) -> dict:
    task = {"taskId": str(uuid4()), "status": "working", "ttlMs": 3_600_000, "pollIntervalMs": 2_000,
              "createdAt": datetime.now(timezone.utc).isoformat()}
    await tasks.write(task)
    await signals.emit(Signal.command(params["name"], correlationid=task["taskId"],
                                      data=params["arguments"]))
    return {"resultType": "task", "task": task}


async def complete(s: Signal) -> None:
    t = await tasks.get(s.correlationid)
    if t is None or t["status"] != "working":
        return
    t.update(status="completed", result={
        "isError": s.kind == "error", "structuredContent": {"type": s.type, **s.data},
        "content": [{"type": "text", "text": s.data.get("reason", s.type)}]})
    await tasks.update(t)


async def on_change_actions(signals: SignalClient) -> None:
    signals.update()
    await warn("notifications/tools/list_changed")
# [/book:sd_mcp_call]
