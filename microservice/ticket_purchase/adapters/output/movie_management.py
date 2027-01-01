from __future__ import annotations

from common.web import http
from our_cinema.common.model import Money
from our_cinema.ticket_purchase.application import ShowtimeForPurchase

MOVIE_MANAGEMENT = "http://movie-management.ourcinema.internal"


class MovieManagementUnavailable(Exception):
    ...

# [book:1]
# [book:3]
class RemoteMovieManagement:
    async def showtime(self, showtime_id: str) -> ShowtimeForPurchase | None:
        # [so:3]
        # [/so:3]
        response = await http.get(f"{MOVIE_MANAGEMENT}/showtimes/{showtime_id}", timeout=0.3)
        # [omit]
        if response.status == 404:
            return None
        if not response.ok:
            raise MovieManagementUnavailable(response.status)
        # [/omit]
        s = response.json()
        return ShowtimeForPurchase(s["id"], Money(s["price"]), frozenset(s["occupied"]), s["rating"])
# [/book:3]
# [/book:1]
