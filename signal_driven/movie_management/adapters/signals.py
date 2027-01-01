from __future__ import annotations

from our_cinema.movie_management.application import GetShowtime
from signals import Cell, Signal, SignalClient

# [book:sd_cell_management]
CELL = (Cell.named("movie-management").in_group("Schedule")
              .emits("MovieRegistered", "ShowtimeScheduled", "ShowtimeCanceled", "Showtime")
              .interested_in("GetShowtime"))
# [/book:sd_cell_management]


async def connect() -> SignalClient:
    return await SignalClient.connect(CELL)


def receive(signals: SignalClient, get: GetShowtime) -> None:
    # [book:sd_management_get]
    async def get_showtime(c: Signal) -> None:
        found = await get.execute(c.get("showtimeId"))
        showtime, movie = found or (None, None)
        await signals.emit(Signal.result("Showtime", correlationid=c.correlationid, data={
            "showtimeId": c.get("showtimeId"), "found": showtime is not None,
            **({"movie": movie.title, "rating": movie.rating, "screen": showtime.screen,
                "start": showtime.start.isoformat()} if showtime else {})}))

    signals.on("GetShowtime", get_showtime)
    # [/book:sd_management_get]
    signals.start()
