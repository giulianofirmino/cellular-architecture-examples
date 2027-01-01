from __future__ import annotations

from our_cinema.common.model import BusinessRule

from ..model import Purchase, ReservationRejected, verify_rating
from .ports import Purchases, Events, MovieManagement


class PurchaseNotFound(Exception):
    pass


class ShowtimeNotFound(BusinessRule):
    code = "SHOWTIME_NOT_FOUND"


class _UseCase:
    def __init__(self, purchases: Purchases, events: Events):
        self.purchases, self.events = purchases, events

    async def _load(self, purchase_id: str) -> Purchase:
        purchase = await self.purchases.por_id(purchase_id)
        if purchase is None:
            raise PurchaseNotFound(purchase_id)
        return purchase

    async def _write_and_publish(self, purchase: Purchase, correlation: str | None) -> None:
        await self.purchases.save(purchase)
        for event in purchase.withdraw_events():
            await self.events.publish(event, correlation)


# [book:create_purchase]
class CreatePurchase(_UseCase):
    # [omit]
    def __init__(self, purchases: Purchases, events: Events, movies: MovieManagement):
        super().__init__(purchases, events)
        self.movies = movies

    # [/omit]
    async def execute(self, customer_id: str, showtime_id: str, cpf: str | None = None, age: int | None = None,
                       correlation: str | None = None, purchase_id: str | None = None) -> Purchase:
        showtime = await self.movies.showtime(showtime_id)
        if showtime is None:
            raise ShowtimeNotFound(showtime_id)
        verify_rating(age, showtime.rating)
        purchase = Purchase.create(customer_id, showtime_id, cpf, id=purchase_id)
        await self._write_and_publish(purchase, correlation)
        return purchase
# [/book:create_purchase]


# [book:reserve_seats]
class ReserveSeats(_UseCase):
    # [omit]
    def __init__(self, purchases: Purchases, events: Events, movies: MovieManagement):
        super().__init__(purchases, events)
        self.movies = movies

    # [/omit]
    async def execute(self, purchase_id: str, seats: list[str], halves: int = 0,
                       correlation: str | None = None) -> Purchase:
        purchase = await self._load(purchase_id)
        showtime = await self.movies.showtime(purchase.showtime_id)
        try:
            purchase.reserve_seats(seats, showtime.price, halves, showtime.occupied)
        except BusinessRule as refusal:
            await self.events.publish(ReservationRejected(purchase.id, refusal.code, str(refusal)), correlation)
            return purchase
        await self._write_and_publish(purchase, correlation)
        return purchase
# [/book:reserve_seats]


# [book:confirm_purchase]
class ConfirmPurchase(_UseCase):
    async def execute(self, purchase_id: str, correlation: str | None = None) -> Purchase:
        purchase = await self._load(purchase_id)
        purchase.confirm()
        await self._write_and_publish(purchase, correlation)
        return purchase
# [/book:confirm_purchase]


class CompletePurchase(_UseCase):
    async def execute(self, purchase_id: str, correlation: str | None = None) -> Purchase:
        purchase = await self._load(purchase_id)
        purchase.complete()
        await self._write_and_publish(purchase, correlation)
        return purchase


class CancelPurchase(_UseCase):
    async def execute(self, purchase_id: str, reason: str, correlation: str | None = None) -> Purchase:
        purchase = await self._load(purchase_id)
        purchase.cancel(reason)
        await self._write_and_publish(purchase, correlation)
        return purchase


class ExpirePurchase(_UseCase):
    async def execute(self, purchase_id: str, correlation: str | None = None) -> Purchase:
        purchase = await self._load(purchase_id)
        if purchase.status.value in ("CREATED", "SEATS_RESERVED"):
            purchase.expire()
            await self._write_and_publish(purchase, correlation)
        return purchase


class CancelShowtimePurchases(_UseCase):
    async def execute(self, showtime_id: str, correlation: str | None = None) -> int:
        canceled = 0
        for purchase in await self.purchases.showtime(showtime_id):
            if purchase.status.value not in ("CANCELED", "EXPIRED", "COMPLETED"):
                purchase.cancel("SHOWTIME_CANCELED")
                await self._write_and_publish(purchase, correlation)
                canceled += 1
        return canceled


class SuspendPurchase(_UseCase):
    async def execute(self, purchase_id: str, reason: str, correlation: str | None = None) -> Purchase:
        purchase = await self._load(purchase_id)
        purchase.suspend(reason)
        await self._write_and_publish(purchase, correlation)
        return purchase


class SuspendCpfPurchases(_UseCase):
    async def execute(self, cpf: str, correlation: str | None = None) -> int:
        suspended = 0
        for purchase in await self.purchases.cpf(cpf):
            if purchase.status.value in ("CREATED", "SEATS_RESERVED"):
                purchase.suspend("FRAUD_DETECTED")
                await self._write_and_publish(purchase, correlation)
                suspended += 1
        return suspended


class GetPurchase:
    def __init__(self, purchases: Purchases):
        self.purchases = purchases

    async def execute(self, purchase_id: str) -> Purchase | None:
        return await self.purchases.por_id(purchase_id)
