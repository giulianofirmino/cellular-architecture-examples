from __future__ import annotations

import time

from common.web import app, http, json, response

MOVIE_MANAGEMENT = "http://movie-management.ourcinema.internal"


# [book:rd_rest_server]
def routes(movie_management):
    @app.get("/movies/{movie_id}/showtimes")
    async def list_showtimes(req, movie_id: str):
        deadline = int(req.headers.get("X-Request-Deadline", 0)) / 1000
        if deadline and time.time() >= deadline:
            return response(504)
        showtimes = await movie_management.list(movie_id, req.query["data"],
                                           correlation=req.headers.get("X-Correlation-Id"))
        return json([{"id": s.id, "screen": s.screen, "start": s.start, "price": s.price} for s in showtimes])
# [/book:rd_rest_server]


# [book:rd_rest_customer]
async def list_showtimes(movie_id: str, data: str, correlation: str, deadline: float) -> list[dict]:
    remaining = deadline - time.time()
    r = await http.get(f"{MOVIE_MANAGEMENT}/movies/{movie_id}/showtimes", params={"data": data}, timeout=remaining,
                       headers={"X-Correlation-Id": correlation, "X-Request-Deadline": str(int(deadline * 1000)),
                                "Accept": "application/json"})
    r.raise_for_status()
    return r.json()
# [/book:rd_rest_customer]
