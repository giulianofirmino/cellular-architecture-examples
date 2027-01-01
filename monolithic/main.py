from __future__ import annotations

from common.web import app
from monolithic.ticket_purchase.adapters.input.http import routes
from monolithic.ticket_purchase.adapters.output.movie_management import LocalMovieManagement
from our_cinema.ticket_purchase.application import GetPurchase, CreatePurchase, ReserveSeats
from our_cinema.movie_management.application import GetShowtime
from our_cinema.memory import PurchasesInMemory, EventsInMemory, MoviesInMemory, ShowtimesInMemory


def build():
    movies, showtimes, purchases, events = MoviesInMemory(), ShowtimesInMemory(), PurchasesInMemory(), EventsInMemory()
    acl = LocalMovieManagement(GetShowtime(showtimes, movies))
    routes(CreatePurchase(purchases, events, acl), ReserveSeats(purchases, events, acl), GetPurchase(purchases))
    return app
