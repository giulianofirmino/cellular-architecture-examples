from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Awaitable, Callable
from uuid import uuid4

from common.pending import pending
from common.web import Request, app, http, json, response

tasks = pending("tasks", "repository of tasks in the A2A Server's database: write, get, "
                              "in_progress(contextId) and update")
TERMINALS = {"completed", "failed", "canceled", "rejected"}


# [book:a2a_server_card]
CARD = {
    "protocolVersion": "0.3.0", "name": "Our Cinema Customer Service", "version": "1.4.0",
    "description": "Answers questions about movies and showtimes and exchanges a purchase's showtime.",
    "url": "https://a2a.ourcinema.com.br/", "preferredTransport": "JSONRPC",
    "capabilities": {"streaming": True, "pushNotifications": True, "stateTransitionHistory": True},
    "defaultInputModes": ["text/plain", "application/json"], "defaultOutputModes": ["text/plain", "application/json"],
    "securitySchemes": {"oauth": {"type": "oauth2", "flows": {"clientCredentials": {
        "tokenUrl": "https://auth.ourcinema.com.br/token", "scopes": {"service": "chat with the agent"}}}}},
    "security": [{"oauth": ["service"]}],
    "skills": [
        {"id": "doubts", "name": "Questions about movies and showtimes", "tags": ["movies", "showtimes"],
         "description": "Answers about movies now showing, times and policies.",
         "examples": ["Is there a subtitled showtime on Saturday night?"]},
        {"id": "exchange-showtime", "name": "Exchange showtime", "tags": ["purchases"],
         "description": "Exchanges a purchase's showtime, after confirming with the customer.",
         "examples": ["I want to exchange purchase c-88 for the 9 p.m. showtime."]}],
}


@app.get("/.well-known/agent-card.json")
async def card(req: Request):
    return json(CARD)
# [/book:a2a_server_card]


# [book:a2a_server_tasks]
Forward = Callable[[dict, dict], Awaitable[None]]


class A2AServer:
    def __init__(self, forward: Forward):
        self.forward = forward
        self.subscribers: dict[str, list[asyncio.Queue]] = {}

    async def send(self, p: dict) -> dict:
        m = p["message"]
        t = await tasks.get(m["taskId"]) if m.get("taskId") else {
            "kind": "task", "id": str(uuid4()), "contextId": m.get("contextId") or str(uuid4()),
            "status": {"state": "submitted"}, "history": [], "artifacts": []}
        t["history"].append(m)
        if cfg := p.get("configuration", {}).get("pushNotificationConfig"):
            t["push"] = cfg
        await self.change(t, "working")
        await self.forward(t, m)
        return t

    async def on_answer(self, msg: dict) -> None:
        t = await tasks.in_progress(msg["correlationid"])
        if t is None:
            return
        speaks = {"kind": "message", "messageId": msg["id"], "role": "agent", "taskId": t["id"],
                "contextId": t["contextId"], "parts": [{"kind": "text", "text": msg["data"].get("text", "")}]}
        if msg["kind"] == "answer":
            t["artifacts"].append({"artifactId": msg["id"], "name": "response", "parts": [
                {"kind": "text", "text": msg["data"]["text"]},
                {"kind": "data", "data": {k: v for k, v in msg["data"].items() if k != "text"}}]})
            await self.change(t, "completed", speaks)
        elif msg["kind"] == "question":
            await self.change(t, "input-required", speaks)
        else:
            await self.change(t, "failed", speaks)

    async def change(self, t: dict, state: str, speaks: dict | None = None) -> None:
        t["status"] = {"state": state, "timestamp": datetime.now(timezone.utc).isoformat(), "message": speaks}
        if speaks:
            t["history"].append(speaks)
        await tasks.update(t)
        update = {"kind": "status-update", "taskId": t["id"], "contextId": t["contextId"],
                       "status": t["status"], "final": state in TERMINALS or state == "input-required"}
        for queue in self.subscribers.get(t["id"], []):
            queue.put_nowait(update)
        if push := t.get("push"):
            await http.post(push["url"], json=update, headers={"X-A2A-Notification-Token": push.get("token", "")})
# [/book:a2a_server_tasks]


# [book:a2a_server_methods]
    async def get(self, p: dict) -> dict:
        t = await tasks.get(p["id"])
        return {**t, "history": t["history"][-p.get("historyLength", len(t["history"])):]}

    async def cancel(self, p: dict) -> dict:
        t = await tasks.get(p["id"])
        if t["status"]["state"] not in TERMINALS:
            await self.change(t, "canceled")
        return t

    async def configure_push(self, p: dict) -> dict:
        t = await tasks.get(p["taskId"])
        t["push"] = p["pushNotificationConfig"]
        await tasks.update(t)
        return p

    async def follow(self, t: dict):
        queue: asyncio.Queue = asyncio.Queue()
        self.subscribers.setdefault(t["id"], []).append(queue)
        yield t
        while t["status"]["state"] not in TERMINALS | {"input-required"}:
            update = await queue.get()
            t["status"] = update["status"]
            yield update
        self.subscribers[t["id"]].remove(queue)

    def publish(self) -> None:
        methods = {"message/send": self.send, "tasks/get": self.get, "tasks/cancel": self.cancel,
                   "tasks/pushNotificationConfig/set": self.configure_push}

        @app.post("/")
        async def jsonrpc(req: Request):
            m = req.json()
            if m["method"] in ("message/stream", "tasks/resubscribe"):
                t = await (self.send(m["params"]) if m["method"] == "message/stream"
                           else tasks.get(m["params"]["id"]))
                events = ({"jsonrpc": "2.0", "id": m["id"], "result": e} async for e in self.follow(t))
                return response(200, events, {"Content-Type": "text/event-stream"})
            return json({"jsonrpc": "2.0", "id": m["id"], "result": await methods[m["method"]](m["params"])})
# [/book:a2a_server_methods]
