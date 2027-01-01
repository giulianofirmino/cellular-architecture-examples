from __future__ import annotations

from common.events import WithoutPublication
from our_cinema.ticket_purchase.application import (CancelShowtimePurchases, ConfirmPurchase, CreatePurchase,
                                                        ExpirePurchase, ReserveSeats)

from .adapters.input.jobs import Expirer
from .adapters.output.event_store import PurchasesInEventStore
from .adapters.output.kafka import purchase_events
from .adapters.output.postgres import PurchasesWithOutbox, PurchasesForCdc, DeadlinesPostgres


def build(pool, eventstore, movie_management, propagation="outbox"):
    purchases, events = {
        "outbox": (PurchasesWithOutbox(pool), WithoutPublication()),
        "cdc": (PurchasesForCdc(pool), WithoutPublication()),
        "event_sourcing": (PurchasesInEventStore(eventstore), WithoutPublication()),
        "direct": (PurchasesForCdc(pool), purchase_events()),
    }[propagation]
    return {
        "create": CreatePurchase(purchases, events, movie_management),
        "reserve": ReserveSeats(purchases, events, movie_management),
        "confirm": ConfirmPurchase(purchases, events),
        "cancel_showtime": CancelShowtimePurchases(purchases, events),
        "expirer": Expirer(DeadlinesPostgres(pool), ExpirePurchase(purchases, events)),
    }
