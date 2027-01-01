from __future__ import annotations

from common.web import app, json, response

from ...application.complete_showtime import PreSaleRestricted, CompleteShowtime, ShowtimeUnavailable


def routes(complete_showtime: CompleteShowtime):
    # [book:33]
    @app.get("/showtimes/{id}")
    async def showtime(req):
        try:
            return json(await complete_showtime.execute(req.params["id"], req.customer))
        except ShowtimeUnavailable:
            return response(404)
        except PreSaleRestricted:
            return response(403)
    # [/book:33]
