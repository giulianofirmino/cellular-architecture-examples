from __future__ import annotations

from common.web import app, json, response
from our_cinema.common.model import BusinessRule
from our_cinema.ticket_purchase.application import GetPurchase, CreatePurchase, ReserveSeats


def routes(create: CreatePurchase, reserve: ReserveSeats, get: GetPurchase):
    @app.post("/purchases")
    async def create_purchase(req):
        request = req.json()
        try:
            purchase = await create.execute(request["customerId"], request["showtimeId"], age=request.get("age"))
        except BusinessRule as refusal:
            return json({"code": refusal.code, "message": str(refusal)}, status=422)
        return json({"id": purchase.id, "status": purchase.status.value}, status=201)

    @app.post("/purchases/{id}/seats")
    async def reserve_seats(req):
        purchase = await reserve.execute(req.params["id"], req.json()["seats"])
        return json({"id": purchase.id, "status": purchase.status.value, "amount": purchase.amount.cents})

    @app.get("/purchases/{id}")
    async def get_purchase(req):
        purchase = await get.execute(req.params["id"])
        if purchase is None:
            return response(404)
        return json({"id": purchase.id, "status": purchase.status.value, "seats": purchase.seats})
