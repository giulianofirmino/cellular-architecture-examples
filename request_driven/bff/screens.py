from __future__ import annotations

import asyncio

from common.web import Request, app, http, json, response

MOVIE_MANAGEMENT = "http://movie-management.ourcinema.internal"


# [book:bff_centralized]
@app.get("/v1/screens/showtimes")
async def showtime_screen(req: Request):
    cinemas, formats, showtimes = await asyncio.gather(
        http.get(f"{MOVIE_MANAGEMENT}/v1/cinemas", params={"city": req.query["city"]}),
        http.get(f"{MOVIE_MANAGEMENT}/v1/formats"),
        http.get(f"{MOVIE_MANAGEMENT}/v1/showtimes", params=req.query))
    return json({"combos": {"cinemas": cinemas.json(), "formats": formats.json()}, "showtimes": showtimes.json()})
# [/book:bff_centralized]


# [book:bff_apartadas]
@app.get("/v1/cinemas")
async def cinemas(req: Request):
    r = await http.get(f"{MOVIE_MANAGEMENT}/v1/cinemas", params={"city": req.query["city"]})
    return response(200, r.json(), {"Cache-Control": "max-age=3600"})


@app.get("/v1/showtimes")
async def showtimes(req: Request):
    r = await http.get(f"{MOVIE_MANAGEMENT}/v1/showtimes", params=req.query)
    return response(200, r.json(), {"Cache-Control": "max-age=60"})
# [/book:bff_apartadas]
