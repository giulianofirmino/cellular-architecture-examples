from __future__ import annotations

import os

from common.web import app, http, json

from ...model.ticket import screen_ticket

ISSUANCE = os.environ.get("TICKET_ISSUANCE", "http://ticket-issuance.ourcinema.internal")


# [book:29]
@app.get("/app/tickets")
async def my_tickets(req):
    tickets = (await http.get(f"{ISSUANCE}/tickets", params={"customerId": req.customer_id, "active": "true"})).json()
    return json([screen_ticket(i) for i in tickets])
# [/book:29]
