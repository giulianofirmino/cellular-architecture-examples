from __future__ import annotations

from our_cinema.movie_management.application import GetShowtime, GetShowtimes
from request_driven.stubs import ListShowtimesReply, MovieManagementServicer, Showtime, grpc


class MovieManagementService(MovieManagementServicer):
    def __init__(self, get_showtimes: GetShowtimes, get_showtime: GetShowtime):
        self.get_showtimes, self.get_showtime = get_showtimes, get_showtime

    async def ListShowtimes(self, request, context):
        showtimes = await self.get_showtimes.execute(request.movie_id)
        if request.data:
            showtimes = [s for s in showtimes if s.start.date().isoformat() == request.data]
        return ListShowtimesReply(showtimes=[_showtime(s) for s in showtimes])

    async def Fetch(self, request, context):
        found = await self.get_showtime.execute(request.id)
        if found is None:
            await context.abort(grpc.StatusCode.NOT_FOUND, "showtime not found")
        return _showtime(found[0])


def _showtime(s):
    return Showtime(id=s.id, movie_id=s.movie_id, screen=s.screen, start=s.start.isoformat(), price=s.price.cents)
