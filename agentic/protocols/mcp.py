from __future__ import annotations

from agentic.models import REASONING_MODEL

try:
    from langchain.agents import create_agent
    from langchain_mcp_adapters.client import MultiServerMCPClient
except ImportError:
    from agentic._missing import MultiServerMCPClient, create_agent


# [book:ag_mcp]
async def build_analyst():
    customer = MultiServerMCPClient({
        "sales": {"transport": "streamable_http",
                   "url": "http://sales-showtime.our-cinema/mcp"},
        "schedule": {"transport": "stdio",
                        "command": "python", "args": ["-m", "mcp_schedule"]},
    })
    tools = await customer.get_tools()
    return create_agent(model=REASONING_MODEL, tools=tools,
                        system_prompt="You answer management's questions about sales and scheduling.")
# [/book:ag_mcp]
