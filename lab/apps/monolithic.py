from __future__ import annotations

from datetime import datetime, timedelta, timezone

from common.web import app, json
from monolithic.ticket_purchase.adapters.input.http import routes
from monolithic.ticket_purchase.adapters.output.movie_management import LocalMovieManagement
from our_cinema.ticket_purchase.application import GetPurchase, CreatePurchase, ReserveSeats
from our_cinema.movie_management.application import RegisterMovie, GetShowtime, ScheduleShowtime
from our_cinema.movie_management.model import Screen
from our_cinema.memory import (PurchasesInMemory, EventsInMemory, MoviesInMemory, ScreensInMemory,
                                  ShowtimesInMemory)

SEATS = ("F7", "F8", "F9", "F10", "G7", "G8", "G9", "G10")


async def build():
    movies, showtimes, purchases, events = MoviesInMemory(), ShowtimesInMemory(), PurchasesInMemory(), EventsInMemory()
    screens = ScreensInMemory(Screen("screen-1", len(SEATS), SEATS))

    movie = await RegisterMovie(movies, events).execute("Sand Planet", "A journey through the desert.", 155, "14")
    tomorrow = datetime.now(timezone.utc).replace(hour=20, minute=0, second=0, microsecond=0) + timedelta(days=1)
    schedule = ScheduleShowtime(movies, screens, showtimes, events)
    showtimes_created = [await schedule.execute(movie.id, "screen-1", tomorrow, 3000),
                       await schedule.execute(movie.id, "screen-1", tomorrow + timedelta(hours=3), 3500)]

    acl = LocalMovieManagement(GetShowtime(showtimes, movies))
    routes(CreatePurchase(purchases, events, acl), ReserveSeats(purchases, events, acl), GetPurchase(purchases))

    @app.get("/_data")
    async def payload(req):
        return json({
            "movie": {"id": movie.id, "title": movie.title, "rating": movie.rating},
            "showtimes": [{"id": s.id, "start": s.start.isoformat(), "price": s.price.cents, "screen": "screen-1",
                         "seats": list(SEATS)} for s in showtimes_created],
            "eventsPublished": [e.type for e, _ in events.published],
        })
    return app
