from __future__ import annotations

import os

from common.web import http
from request_driven.stubs import PurchasesStub, CreatePurchaseRequest, ListShowtimesRequest, MovieManagementStub, channel

PURCHASES = os.environ.get("TICKET_PURCHASE", "http://ticket-purchase.ourcinema.internal")
CART = os.environ.get("SHOPPING_CART", "http://shopping-cart.ourcinema.internal")
ISSUANCE = os.environ.get("TICKET_ISSUANCE", "http://ticket-issuance.ourcinema.internal")
MOVIES = os.environ.get("MOVIE_MANAGEMENT", "http://movie-management.ourcinema.internal")


class HttpTicketPurchase:
    def __init__(self):
        self.grpc = PurchasesStub(channel("purchases"))

    # [book:47]
    async def create(self, request: dict, deadline: float) -> dict:
        response = await self.grpc.Create(CreatePurchaseRequest(customer_id=request["customerId"], showtime_id=request["showtimeId"],
                                                            seats=request["seats"]),
                                         timeout=deadline)
        return {"id": response.id, "status": response.status, "total": response.amount}
    # [/book:47]

    async def customer(self, customer_id):
        return (await http.get(f"{PURCHASES}/purchases", params={"customerId": customer_id}, timeout=0.5)).json()

    async def do_dia(self, cinema_id, data):
        return (await http.get(f"{PURCHASES}/purchases", params={"cinemaId": cinema_id, "data": data})).json()


class HttpShoppingCart:
    async def authorize(self, purchase_id, amount):
        return (await http.post(f"{CART}/payments", json={"purchaseId": purchase_id, "amount": amount},
                                headers={"Idempotency-Key": f"pay-{purchase_id}"}, timeout=1.5)).json()

    async def purchase_payments(self, purchase_ids):
        return (await http.get(f"{CART}/payments", params={"purchaseIds": ",".join(purchase_ids)})).json()


class HttpTicketIssuance:
    async def purchase_tickets(self, purchase_ids):
        return (await http.get(f"{ISSUANCE}/tickets", params={"purchaseIds": ",".join(purchase_ids)})).json()


class GrpcMovieManagement:
    def __init__(self):
        self.movie_management = MovieManagementStub(channel("movie_management"))

    # [book:17]
    async def list_showtimes(self, movie_id: str, data: str) -> list[dict]:
        response = await self.movie_management.ListShowtimes(
            ListShowtimesRequest(movie_id=movie_id, data=data), timeout=0.5)
        # [omit]
        return [{"id": s.id, "screen": s.screen, "start": s.start, "price": s.price} for s in response.showtimes]
        # [/omit]
    # [/book:17]

    async def now_showing(self, cinema_id, timeout=None):
        return (await http.get(f"{MOVIES}/movies", params={"cinemaId": cinema_id}, timeout=timeout or 0.5)).json()

    async def showtimes_today(self, cinema_id):
        return (await http.get(f"{MOVIES}/showtimes", params={"cinemaId": cinema_id, "data": "today"})).json()

    async def movies(self, ids):
        return (await http.get(f"{MOVIES}/movies", params={"ids": ",".join(sorted(ids))})).json()
