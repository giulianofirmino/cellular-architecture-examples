from __future__ import annotations

try:
    from langchain.tools import ToolRuntime, tool
except ImportError:
    from agentic._missing import ToolRuntime, tool

from agentic.multi.applications.sales import sales
from common.web import Request, app, json, http

SALES = "http://sales-agent.our-cinema"
CHANNEL = "http://channel-chat.our-cinema"


# [book:ag_multiapp_transfer]
@tool("transfer_to_sales", description="When the customer wants to buy or exchange tickets.")
async def transfer_to_sales(reason: str, runtime: ToolRuntime) -> str:
    conversation = runtime.config["configurable"]["thread_id"]
    history = [{"role": m.type, "text": m.content} for m in runtime.state["messages"]]
    await http.post(f"{SALES}/agent/conversations",
                    json={"conversation_id": conversation, "reason": reason, "history": history})
    await http.put(f"{CHANNEL}/conversations/{conversation}", json={"agent": SALES})
    return "Conversation transferred to sales."
# [/book:ag_multiapp_transfer]


# [book:ag_multiapp_receive]
@app.post("/agent/conversations")
async def receive_conversation(req: Request):
    m = req.json()
    config = {"configurable": {"thread_id": m["conversation_id"]}}
    previous = [{"role": "user" if h["role"] == "human" else "assistant", "content": h["text"]}
                  for h in m["history"] if h["role"] in ("human", "ai") and h["text"]]
    r = await sales.ainvoke({"messages": previous + [{"role": "user", "content":
                                f"Conversation received from customer service. Reason: {m['reason']}"}]}, config=config)
    await http.post(f"{CHANNEL}/conversations/{m['conversation_id']}/messages", json={"text": r["messages"][-1].content})
    return json({"received": True})
# [/book:ag_multiapp_receive]
