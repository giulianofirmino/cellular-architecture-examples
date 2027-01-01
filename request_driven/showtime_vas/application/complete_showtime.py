from __future__ import annotations

import asyncio
from typing import Protocol


class Services(Protocol):
    async def showtime(self, showtime_id: str) -> dict | None: ...
    async def movie(self, movie_id: str) -> dict: ...
    async def available_seats(self, showtime_id: str) -> list[str]: ...
    async def price(self, showtime_id: str, customer) -> dict: ...


class ShowtimeUnavailable(Exception):
    pass


class PreSaleRestricted(Exception):
    pass


# [book:33]
class CompleteShowtime:
    # [omit]
    def __init__(self, services: Services):
        self.services = services

    # [/omit]
    async def execute(self, showtime_id: str, customer) -> dict:
        s = self.services
        showtime = await s.showtime(showtime_id)
        if not showtime or showtime["status"] == "CANCELED":
            raise ShowtimeUnavailable(showtime_id)
        if showtime["preSale"] and not (customer and customer.pre_sale_released):
            raise PreSaleRestricted(showtime_id)
        movie, seats, price = await asyncio.gather(
            s.movie(showtime["movieId"]), s.available_seats(showtime_id),
            s.price(showtime_id, customer))
        return {**showtime, "movie": movie, "seats": seats, "price": price,
                "rating": movie["rating"]}
# [/book:33]
