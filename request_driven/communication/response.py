from __future__ import annotations

from common.web import Request, app, http, json

MOVIE_MANAGEMENT = "http://movie-management.ourcinema.internal"


# [book:rcp_response]
@app.get("/v1/showtimes/{id}")
async def showtime(req: Request):
    r = await http.get(f"{MOVIE_MANAGEMENT}/v1/showtimes/{req.params['id']}", timeout=2.0)
    return json(r.json())
# [/book:rcp_response]
