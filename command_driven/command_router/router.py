from __future__ import annotations

from common.boxes import Boxes, failure_message
from common.web import json_loads

SOURCE = "command-router"

# [book:cd_router]
ROUTES = {
    "CreatePurchase": "ticket-purchase.inbound",
    "ReserveSeats": "ticket-purchase.inbound",
    "ExchangeShowtime": "ticket-purchase.inbound",
    "IssueSecondVia": "ticket-issuance.inbound",
}


async def route(channel, origin: str = "ticket-checkout.outbound"):
    boxes = Boxes(channel)
    queue = await channel.declare_queue(origin, durable=True)
    async with queue.iterator() as messages:
        async for m in messages:
            async with m.process():
                cmd = json_loads(m.body)
                destination = ROUTES.get(cmd["type"])
                if destination is None:
                    await boxes.send(f"{origin}.dlq", failure_message(cmd, LookupError(cmd["type"]), SOURCE))
                    continue
                await boxes.send(destination, cmd)
# [/book:cd_router]
