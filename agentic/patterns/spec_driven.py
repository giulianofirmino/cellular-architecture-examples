from __future__ import annotations

import pathlib
import re

from pydantic import BaseModel
from agentic.models import REASONING_MODEL

try:
    from langchain.agents import create_agent
except ImportError:
    from agentic._missing import create_agent


# [book:ag_spec_driven]
class Result(BaseModel):
    completed: bool
    account: str


executor = create_agent(REASONING_MODEL, tools=[],
                        response_format=Result,
                        system_prompt="Execute only the requested task, following the specification. "
                                      "Do not create new tasks or change the order.")


async def execute(folder: str) -> list[str]:
    spec = pathlib.Path(folder, "spec.md").read_text()
    items = pathlib.Path(folder, "tasks.md")
    accounts = []
    for line in items.read_text().splitlines():
        if not (m := re.match(r"- \[ \] (T\d+) (.+)", line)):
            continue
        r = await executor.ainvoke({"messages": [{"role": "user", "content":
            f"Specification:\n{spec}\n\nTask {m[1]}: {m[2]}"}]})
        result = r["structured_response"]
        accounts.append(f"{m[1]}: {result.account}")
        if not result.completed:
            break
        items.write_text(items.read_text().replace(f"- [ ] {m[1]} ", f"- [x] {m[1]} "))
    return accounts
# [/book:ag_spec_driven]
