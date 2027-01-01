from __future__ import annotations

import os
from secrets import token_hex

from common.web import app, json, response
from our_cinema.shopping_cart.application import ApprovePayment, RecordResult, GatewayResponse

URL = os.environ.get("URL", "https://shopping-cart.ourcinema.internal")


def routes(approve: ApprovePayment, record_result: RecordResult, webhooks):
    @app.post("/payments")
    async def pay(req):
        request = req.json()
        payment = await approve.execute(request["purchaseId"], request["amount"],
                                           key=req.headers["Idempotency-Key"],
                                           correlation=req.headers.get("X-Correlation-Id"),
                                           gateway_callback=f"{URL}/webhooks/gateway",
                                           callback=request.get("callbackUrl"))
        return json({"id": payment.id, "status": payment.status.value}, status=202)

    @app.post("/webhooks/gateway")
    async def gateway_result(req):
        r = req.json()
        await record_result.execute(r["paymentId"],
                                           GatewayResponse(r["status"] == "AUTHORIZED", r.get("authorization")))
        return response(200)

    # [book:22]
    @app.post("/webhooks")
    async def record_webhook(req):
        body = req.json()
        record = await webhooks.record(event=body["event"], url=body["url"], secret=token_hex(32))
        return json(record, status=201)
    # [/book:22]
