from __future__ import annotations

import asyncio
import json
import os

from signal_driven.agents.tools import Tools

try:
    from anthropic import AsyncAnthropic
except ImportError:
    from common.pending import pending
    AsyncAnthropic = pending("anthropic", "pip install anthropic")

# [book:sd_llm]
MODEL = os.environ.get("LLM_MODEL", "")

async def chat(system: str, messages: list[dict], tools: Tools,
                    conversation: str, limit: int = 8) -> str:
    """Calls the model with the tools until it answers without requesting any."""
    customer = AsyncAnthropic()
    for _ in range(limit):
        response = await customer.messages.create(model=MODEL, max_tokens=1024, system=system,
                                                 tools=tools.definitions(), messages=messages)
        if response.stop_reason != "tool_use":
            return "".join(b.text for b in response.content if b.type == "text")
        requests = [b for b in response.content if b.type == "tool_use"]
        returns = await asyncio.gather(*(tools.call(p.name, p.input, conversation) for p in requests))
        messages.append({"role": "assistant", "content": response.content})
        messages.append({"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": p.id, "content": json.dumps(r, ensure_ascii=False)}
            for p, r in zip(requests, returns)]})
    raise RuntimeError("the model did not finish within the call limit")
# [/book:sd_llm]
