from __future__ import annotations

import asyncio
import time
from uuid import uuid4

from common.pending import pending
from common.web import Request, app, in_background, http, json, response

payments = pending("payments", "repository of payments: write and get")
charge = pending("charge", "use case that charges the PIX and updates the status")
CART = "https://shopping-cart.ourcinema.internal"


# [book:rcp_polling_server]
@app.post("/v1/payments")
async def pay(req: Request):
    payment = {"id": str(uuid4()), **req.json(), "status": "PROCESSING"}
    await payments.write(payment)
    in_background(charge.execute(payment))
    return response(202, {"id": payment["id"]}, {
        "Location": f"/v1/payments/{payment['id']}/status",
        "Retry-After": "2"})


@app.get("/v1/payments/{id}/status")
async def status(req: Request):
    p = await payments.get(req.params["id"])
    if p["status"] == "PROCESSING":
        return response(200, {"status": "PROCESSING"}, {"Retry-After": "2"})
    return response(303, None, {"Location": f"/v1/payments/{p['id']}"})
# [/book:rcp_polling_server]


# [book:rcp_polling_customer]
async def pay_and_follow(request: dict, deadline: float = 120.0) -> dict:
    r = await http.post(f"{CART}/v1/payments", json=request, headers={"Idempotency-Key": request["purchaseId"]})
    status, limit = r.headers["Location"], time.monotonic() + deadline
    while time.monotonic() < limit:
        await asyncio.sleep(int(r.headers.get("Retry-After", "2")))
        r = await http.get(f"{CART}{status}", follow_redirects=True)
        if r.json().get("status") != "PROCESSING":
            return r.json()
    raise TimeoutError(f"payment without a result in {deadline} s")
# [/book:rcp_polling_customer]
