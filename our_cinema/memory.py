from __future__ import annotations

from our_cinema.shopping_cart.application import GatewayResponse
from our_cinema.common.memory import CommandsInMemory, EventsInMemory, RepositoryInMemory  # noqa: F401
from our_cinema.ticket_purchase.application import ShowtimeForPurchase


class PurchasesInMemory(RepositoryInMemory):
    async def showtime(self, showtime_id):
        return [c for c in self.all() if c.showtime_id == showtime_id]

    async def cpf(self, cpf):
        return [c for c in self.all() if c.cpf == cpf]


class PaymentsInMemory(RepositoryInMemory):
    async def purchase(self, purchase_id):
        return next((p for p in self.all() if p.purchase_id == purchase_id), None)

    async def cpf_pending(self, cpf):
        return [p for p in self.all() if p.cpf == cpf and p.status.value == "PENDING"]


class MapsInMemory(RepositoryInMemory):
    async def purchase(self, purchase_id):
        return next((m for m in self.all() if m.purchase(purchase_id)), None)


class MoviesInMemory(RepositoryInMemory):
    async def now_showing(self):
        return self.all()


class ShowtimesInMemory(RepositoryInMemory):
    async def movie(self, movie_id):
        return [s for s in self.all() if s.movie_id == movie_id]


class ScreensInMemory:
    def __init__(self, *screens):
        self.screens = {s.id: s for s in screens}

    async def por_id(self, id):
        return self.screens.get(id)


class LocalMovieManagement:
    def __init__(self, showtimes: ShowtimesInMemory):
        self.showtimes = showtimes

    async def showtime(self, showtime_id):
        s = await self.showtimes.por_id(showtime_id)
        if s is None or s.canceled:
            return None
        return ShowtimeForPurchase(s.id, s.price, frozenset(s.occupied))


class FakeGateway:
    def __init__(self, reject: set[int] = frozenset()):
        self.reject, self.charges, self.refunds, self.keys = reject, [], [], set()

    async def charge_now(self, payment, idempotency_key):
        if idempotency_key not in self.keys:
            self.keys.add(idempotency_key)
            self.charges.append(payment.id)
        approved = payment.amount.cents not in self.reject
        return GatewayResponse(approved, "AUT-" + payment.id[:6] if approved else None)

    async def charge(self, payment, callback, idempotency_key):
        self.keys.add(idempotency_key)
        self.charges.append(payment.id)

    async def refund(self, payment):
        self.refunds.append(payment.id)


class ProcessedInMemory:
    def __init__(self):
        self.keys = set()

    async def exists(self, key):
        return key in self.keys

    async def record(self, key, expires_at):
        self.keys.add(key)


class AgendaInMemory:
    def __init__(self):
        self.deadlines = []

    async def schedule(self, correlation, purchase_id, em):
        self.deadlines.append((correlation, purchase_id, em))
