from __future__ import annotations

import asyncio
import os
from uuid import uuid4

from common.boxes import Boxes, command
from common.web import app, json, response

SOURCE = "my-tickets-vas"
RESPONSES = os.environ.get("MY_TICKETS", "https://my-tickets.ourcinema.internal") + "/callbacks/responses"


class Pending:
    def __init__(self):
        self._future: dict[str, asyncio.Future] = {}

    def wait(self, command_id: str) -> asyncio.Future:
        f = asyncio.get_running_loop().create_future(); self._future[command_id] = f; return f

    def arrived(self, response: dict) -> None:
        f = self._future.pop(response.get("inreplyto"), None)
        if f and not f.done():
            f.set_result(response)


# [book:cd_result_composition]
class CustomerPurchases:
    def __init__(self, boxes: Boxes, pending: Pending, deadline: float = 3.0):
        self.boxes, self.pending, self.deadline = boxes, pending, deadline

    async def get(self, destination: str, type: str, payload: dict, correlation: str) -> dict:
        cmd = command(type, payload, correlation, SOURCE, RESPONSES)
        response = self.pending.wait(cmd["id"])
        await self.boxes.send(f"{destination}.inbound", cmd)
        r = await asyncio.wait_for(response, timeout=self.deadline)
        if r["kind"] == "error":
            raise LookupError(r["data"])
        return r["data"]

    async def execute(self, customer_id: str) -> dict:
        c = str(uuid4())
        purchases = (await self.get("purchases", "GetCustomerPurchases", {"customerId": customer_id}, c))["purchases"]
        showtimes, tickets = await asyncio.gather(
            self.get("schedule", "GetShowtimes", {"ids": [x["showtimeId"] for x in purchases]}, c),
            self.get("tickets", "GetTickets", {"purchaseIds": [x["id"] for x in purchases]}, c))
        by_showtime = {s["id"]: s for s in showtimes["showtimes"]}
        by_purchase = {i["purchaseId"]: i for i in tickets["tickets"]}
        return {"customerId": customer_id, "purchases": [
            {**x, "showtime": by_showtime.get(x["showtimeId"]), "tickets": by_purchase.get(x["id"], {}).get("codes", [])}
            for x in purchases]}
# [/book:cd_result_composition]


def routes(customer_purchases: CustomerPurchases):
    @app.get("/customers/{id}/purchases")
    async def purchases(req):
        return json(await customer_purchases.execute(req.params["id"]))


def projection(pending: Pending):
    @app.post("/callbacks/responses")
    async def on_answer(req):
        pending.arrived(req.json())
        return response(204)
