from __future__ import annotations

from common.web import app, json, response

from ...application.wait_limited import ReserveWithWait


def routes(reserve: ReserveWithWait):
    # [book:129]
    @app.post("/purchases/{id}/seats")
    async def reserve_seats(req):
        status, body = await reserve.execute(req.params["id"], req.json())
        return json(body, status=status)

    @app.post("/callbacks/responses")
    async def on_answer(req):
        await reserve.on_receive(req.json())
        return response(204)
    # [/book:129]
