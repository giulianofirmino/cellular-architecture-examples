from __future__ import annotations

from our_cinema.ticket_purchase.application import MovieManagement, ShowtimeForPurchase  # noqa: F401
from our_cinema.movie_management.application import GetShowtime


# [book:1]
class LocalMovieManagement:
    def __init__(self, get_showtime: GetShowtime):
        self.get_showtime = get_showtime

    async def showtime(self, showtime_id: str) -> ShowtimeForPurchase | None:
        found = await self.get_showtime.execute(showtime_id)
        if found is None:
            return None
        showtime, movie = found
        return ShowtimeForPurchase(showtime.id, showtime.price, frozenset(showtime.occupied), movie.rating)
# [/book:1]
