from __future__ import annotations

from common.web import app, json

from ..output.postgres import MyTicketsPostgres


def routes(my_tickets: MyTicketsPostgres):
    # [book:36]
    @app.get("/purchases")
    async def customer_purchases(req):
        return json(await my_tickets.customer_issued(req.customer_id))
    # [/book:36]
