from __future__ import annotations

from common.boxes import Boxes
from common.web import json_loads


# [book:134a]
async def execute(channel):
    boxes = Boxes(channel)
    dlq = await channel.declare_queue("shopping-cart.inbound.dlq", durable=True)
    async with dlq.iterator() as messages:
        async for m in messages:
            async with m.process():
                msg = json_loads(m.body)
                details, original = msg["data"]["failureDetails"], msg["data"]["originalCommand"]
                attempts = int((m.headers or {}).get("attempts", 0)) + 1
                final = not details["retryable"] or attempts > 5
                original.setdefault("headers", {}).update({"attempts": str(attempts), "final": str(final).lower()})
                await boxes.send("shopping-cart.inbound", original,
                                    delay=0 if final else 2 ** attempts)
# [/book:134a]
