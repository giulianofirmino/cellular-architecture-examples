from __future__ import annotations

import os
from datetime import datetime, timezone
from uuid import uuid4

from common.channels import consume
from common.pending import pending
from common.web import Request, app, http, json

PURCHASES = os.environ.get("PURCHASES", "http://ticket-purchase")
READ = os.environ.get("VAS", "http://my-tickets-vas")
tasks = pending("tasks", "repository of tasks in the MCP server's database: write, get and update")


# [book:ed_mcp_tools]
TOOLS = [
    {"name": "get_purchase", "title": "Look up purchase",
     "description": "Looks up the purchase: movie, showtime, seats, amount and status.",
     "inputSchema": {"type": "object", "required": ["purchaseId"], "properties": {"purchaseId": {"type": "string"}}},
     "annotations": {"readOnlyHint": True}},
    {"name": "exchange_showtime", "title": "Exchange showtime",
     "description": "Exchanges a purchase's showtime, after the customer confirms.",
     "inputSchema": {"type": "object", "required": ["purchaseId", "showtimeId", "seats"],
                     "properties": {"purchaseId": {"type": "string"}, "showtimeId": {"type": "string"},
                                    "seats": {"type": "array", "items": {"type": "string"}}}},
     "annotations": {"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True}},
]


async def list_tools(params: dict) -> dict:
    return {"tools": TOOLS}
# [/book:ed_mcp_tools]


# [book:ed_mcp_call]
async def call_tool(params: dict) -> dict:
    name, args = params["name"], params["arguments"]
    if name == "get_purchase":
        purchase = (await http.get(f"{READ}/purchases/{args['purchaseId']}")).json()
        return {"resultType": "complete", "structuredContent": purchase,
                "content": [{"type": "text", "text": f"Purchase {purchase['purchaseId']}: {purchase['status']}"}]}
    task = {"taskId": str(uuid4()), "status": "working", "ttlMs": 3_600_000, "pollIntervalMs": 2_000,
              "purchaseId": args["purchaseId"], "createdAt": datetime.now(timezone.utc).isoformat()}
    await tasks.write(task)
    await http.post(f"{PURCHASES}/purchases/{args['purchaseId']}/exchange", json=args,
                    headers={"correlationid": task["taskId"], "Idempotency-Key": task["taskId"]})
    return {"resultType": "task", "task": task}
# [/book:ed_mcp_call]


# [book:ed_mcp_events]
@consume("ticket-purchase.outbound")
async def on_receive(e):
    t = await tasks.get(e["correlationid"])
    if t is None or t["status"] != "working":
        return
    t.update(status="completed", lastUpdatedAt=e["time"], result={
        "isError": e["kind"] == "error",
        "structuredContent": {"type": e["type"], **e["data"]},
        "content": [{"type": "text", "text": e["data"].get("reason", e["type"])}]})
    await tasks.update(t)
# [/book:ed_mcp_events]


# [book:ed_mcp_tasks]
async def get_task(params: dict) -> dict:
    return {"resultType": "complete", **await tasks.get(params["taskId"])}


async def cancel_task(params: dict) -> dict:
    t = await tasks.get(params["taskId"])
    await http.delete(f"{PURCHASES}/purchases/{t['purchaseId']}/exchange",
                      headers={"correlationid": t["taskId"], "Idempotency-Key": f"cancel:{t['taskId']}"})
    t.update(status="cancelled")
    await tasks.update(t)
    return {"resultType": "complete"}


METHODS = {"tools/list": list_tools, "tools/call": call_tool,
           "tasks/get": get_task, "tasks/cancel": cancel_task}


@app.post("/mcp")
async def mcp(req: Request):
    m = req.json()
    return json({"jsonrpc": "2.0", "id": m["id"], "result": await METHODS[m["method"]](m.get("params", {}))})
# [/book:ed_mcp_tasks]
