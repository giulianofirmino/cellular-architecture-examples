from __future__ import annotations

import asyncio

from common.resilience import DataLoader, with_deadline, with_reservation

from ..model import screens
from .ports import Cache, ShoppingCart, TicketPurchase, TicketIssuance, MovieManagement, Optional


class MyPurchases:
    def __init__(self, purchases: TicketPurchase, cart: ShoppingCart, issuance: TicketIssuance):
        self.purchases, self.cart, self.issuance = purchases, cart, issuance

    # [book:24]
    async def execute(self, customer_id: str) -> list[dict]:
        purchases = await self.purchases.customer(customer_id)
        purchase_ids = [c["id"] for c in purchases]
        payments, tickets = await asyncio.gather(
            self.cart.purchase_payments(purchase_ids),
            self.issuance.purchase_tickets(purchase_ids))
        return screens.my_purchases(purchases, payments, tickets)
    # [/book:24]


class DayReport:
    def __init__(self, purchases: TicketPurchase, movies: MovieManagement):
        self.purchases, self.movies = purchases, movies

    # [book:26]
    async def execute(self, cinema_id: str, data: str) -> list[dict]:
        purchases = await self.purchases.do_dia(cinema_id, data)
        ids = {c["movieId"] for c in purchases}
        movies = {f["id"]: f for f in await self.movies.movies(ids=ids)}
        for purchase in purchases:
            purchase["movie"] = movies.get(purchase["movieId"])
        return purchases
    # [/book:26]


# [book:27]
def movie_loader(movie_management: MovieManagement) -> DataLoader:
    async def load_movies(ids):
        movies = {f["id"]: f for f in await movie_management.movies(ids=set(ids))}
        return [movies.get(id) for id in ids]
    return DataLoader(load_movies)
# [/book:27]


class MoviesNowShowing:
    def __init__(self, movies: MovieManagement, cache: Cache):
        self.movies, self.cache = movies, cache

    # [book:40]
    async def execute(self, cinema_id: str) -> dict:
        try:
            movies = await self.movies.now_showing(cinema_id, timeout=0.8)
            await self.cache.set(f"now-showing:{cinema_id}", movies, ttl=86400)
            return {"movies": movies, "updated": True}
        except Exception:
            previous = await self.cache.get(f"now-showing:{cinema_id}")
            if previous:
                return {"movies": previous, "updated": False}
            return {"movies": [], "updated": False}
    # [/book:40]


class StartScreen:
    def __init__(self, movies: MovieManagement, optional: Optional):
        self.movies, self.optional = movies, optional

    # [book:46]
    async def execute(self, cinema_id: str, user_id: str) -> dict:
        movies, showtimes = await asyncio.gather(
            with_reservation(lambda: self.movies.now_showing(cinema_id), 0.12),
            self.movies.showtimes_today(cinema_id))
        o = self.optional
        optional = await asyncio.gather(
            with_deadline(o.user_tickets(user_id), 0.3),
            with_deadline(o.combos(cinema_id), 0.2),
            with_deadline(o.recommendations(user_id), 0.25),
            with_deadline(o.banners(cinema_id), 0.15),
            return_exceptions=True)
        return screens.start_screen(movies, showtimes, *optional)
    # [/book:46]


class Buy:
    def __init__(self, purchases: TicketPurchase, cart: ShoppingCart):
        self.purchases, self.cart = purchases, cart

    # [book:44]
    async def execute(self, request: dict) -> dict:
        # [so:47]
        # [/so:47]
        # [book:47]
        purchase = await self.purchases.create(request, deadline=2.0)
        # [/book:47]
        payment = await self.cart.authorize(purchase_id=purchase["id"], amount=purchase["total"])
        return {**purchase, "payment": payment}
    # [/book:44]
