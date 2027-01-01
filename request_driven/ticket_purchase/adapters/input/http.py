from __future__ import annotations

import hmac
import os
import time

from common.web import app, http, json, json_loads, response
from our_cinema.common.model import BusinessRule
from our_cinema.ticket_purchase.application import DrivePurchase, CreatePurchase, ReserveSeats

from ..output.movie_management import remaining_deadline

PAYMENT_SECRET = os.environ.get("PAYMENT_SECRET", "defined-in-secret-vault").encode()
SHOWTIMES = os.environ.get("SHOWTIMES", "http://movie-management.ourcinema.internal")


def routes(create: CreatePurchase, reserve: ReserveSeats, drive: DrivePurchase, callbacks, configuration):
    # [book:44]
    @app.post("/purchases")
    async def create_purchase(req):
        body = req.json()
        try:
            purchase = await create.execute(body["customerId"], body["showtimeId"], age=body.get("age"),
                                          correlation=req.headers.get("X-Correlation-Id"))
            purchase = await reserve.execute(purchase.id, body["seats"])
        except BusinessRule as refusal:
            return json({"code": refusal.code, "message": str(refusal)}, status=422)
        return json({"id": purchase.id, "status": purchase.status.value, "total": purchase.amount.cents},
                    status=201)
    # [/book:44]

    # [book:50]
    @app.post("/callbacks/payment")
    async def payment_callback(req):
        subscription = hmac.new(PAYMENT_SECRET, req.body, "sha256").hexdigest()
        if not hmac.compare_digest(subscription, req.headers.get("X-Signature", "")):
            return response(401)
        body = json_loads(req.body)
        if await callbacks.already_processed(body["paymentId"]):
            return response(200)
        approved = body["status"] == "APPROVED"
        await drive.execute("PaymentApproved" if approved else "PaymentDeclined",
                                "event" if approved else "error", body,
                                correlation=req.headers["X-Correlation-Id"], message_id=body["paymentId"])
        await callbacks.record(body["paymentId"])
        return response(200)
    # [/book:50]

    # [book:23]
    @app.post("/webhooks/payment")
    async def payment_webhook(req):
        secret = await configuration.read("paymentSecret")
        expected = hmac.new(secret.encode(), req.body, "sha256").hexdigest()
        if not hmac.compare_digest(expected, req.headers.get("X-Signature", "")):
            return response(401)
        message = json_loads(req.body)
        await drive.execute(message["type"], message["kind"], message["data"],
                                correlation=message["correlationid"], message_id=message["id"])
        return response(200)
    # [/book:23]

    # [book:48]
    @app.get("/purchases/{id}/showtime")
    async def purchase_showtime(req):
        deadline = float(req.headers["X-Request-Deadline"])
        remaining = deadline - time.time()
        if remaining <= 0:
            return response(504)
        showtime = await http.get(f"{SHOWTIMES}/showtimes/{req.params['id']}",
                                headers={"X-Request-Deadline": str(deadline)},
                                timeout=remaining)
        return json(showtime.json())
    # [/book:48]

    return remaining_deadline
