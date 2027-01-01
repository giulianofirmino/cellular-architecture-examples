from __future__ import annotations

from common.web import app, json, response
from our_cinema.movie_management.application import GetMovie, GetShowtime


def routes(get_movie: GetMovie, get_showtime: GetShowtime):
    # [book:2]
    @app.get("/movies/{id}")
    async def movie(req):
        movie = await get_movie.execute(req.params["id"])
        if movie is None:
            return response(404)
        return json({"id": movie.id, "title": movie.title,
                     "rating": movie.rating})

    @app.get("/showtimes/{id}")
    async def showtime(req):
        # [omit]
        found = await get_showtime.execute(req.params["id"])
        if found is None or found[0].canceled:
            return response(404)
        s, f = found
        return json({"id": s.id, "movieId": f.id, "rating": f.rating, "screen": s.screen,
                     "start": s.start.isoformat(), "price": s.price.cents, "occupied": sorted(s.occupied)})
        # [/omit]
    # [/book:2]
