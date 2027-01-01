from __future__ import annotations

from agentic.multi.crew import launch
from common.channels import consume, publish


# [book:md_crew]
@consume("launch.inbound")
async def prepare(msg):
    if msg["type"] != "LaunchPlanQuestion":
        return
    result = await launch.akickoff(inputs={"movie": msg["data"]["movie"]})
    await publish("launch.outbound", {"kind": "answer", "type": "LaunchPlanResponse",
                                           "correlationid": msg["correlationid"], "inreplyto": msg["id"],
                                           "data": {"movie": msg["data"]["movie"], "response": result.raw}})
# [/book:md_crew]
