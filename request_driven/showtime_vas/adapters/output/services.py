from __future__ import annotations

import os

from common.web import http

MOVIES = os.environ.get("MOVIE_MANAGEMENT", "http://movie-management.ourcinema.internal")
SCREENS = os.environ.get("SCREENS", "http://screens.ourcinema.internal")
PRICES = os.environ.get("PRICES", "http://prices.ourcinema.internal")


class HttpServices:
    async def showtime(self, showtime_id):
        r = await http.get(f"{MOVIES}/showtimes/{showtime_id}", timeout=0.3)
        return r.json() if r.ok else None

    async def movie(self, movie_id):
        return (await http.get(f"{MOVIES}/movies/{movie_id}", timeout=0.3)).json()

    async def available_seats(self, showtime_id):
        return (await http.get(f"{SCREENS}/showtimes/{showtime_id}/seats", params={"available": "true"}, timeout=0.3)).json()

    async def price(self, showtime_id, customer):
        params = {"inputHalf": str(bool(customer and customer.input_half)).lower()}
        return (await http.get(f"{PRICES}/showtimes/{showtime_id}", params=params, timeout=0.3)).json()
