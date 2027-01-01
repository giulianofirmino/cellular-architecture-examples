from __future__ import annotations

import asyncio
import os
from uuid import uuid4

from common.boxes import command

SOURCE = "checkout-bff"
RESPONSES = os.environ.get("CHECKOUT", "https://checkout.ourcinema.internal") + "/callbacks/responses"


class ReserveWithWait:
    def __init__(self, boxes, deadline: float = 2.0):
        self.boxes, self.deadline = boxes, deadline
        self.pending: dict[str, asyncio.Future] = {}

    # [book:129]
    async def execute(self, purchase_id: str, seats: list[str]) -> tuple[int, dict]:
        cmd = command("ReserveSeats", {"purchaseId": purchase_id, "seats": seats}, str(uuid4()), SOURCE,
                      reply_to=RESPONSES)
        self.pending[cmd["correlationid"]] = asyncio.get_running_loop().create_future()
        await self.boxes.send("ticket-checkout.outbound", cmd)
        try:
            r = await asyncio.wait_for(self.pending[cmd["correlationid"]], timeout=self.deadline)
        except asyncio.TimeoutError:
            return 202, {"correlationid": cmd["correlationid"]}
        finally:
            self.pending.pop(cmd["correlationid"], None)
        return (422 if r["kind"] == "error" else 200), r["data"]

    async def on_receive(self, result: dict) -> None:
        if result["correlationid"] in self.pending:
            self.pending[result["correlationid"]].set_result(result)
    # [/book:129]
