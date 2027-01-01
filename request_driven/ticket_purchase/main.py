from __future__ import annotations

from our_cinema.ticket_purchase.application import (CancelPurchase, CompletePurchase, DrivePurchase,
                                                        ConfirmPurchase, CreatePurchase, ReserveSeats)
from our_cinema.memory import AgendaInMemory, PurchasesInMemory, EventsInMemory, RepositoryInMemory

from .adapters.input import http
from .adapters.output.cart import PaymentsByCallback
from .adapters.output.issuance import GrpcIssuance
from .adapters.output.movie_management import GrpcMovieManagement


class CommandsByCall:
    def __init__(self, **by_context):
        self.by_context = by_context

    async def send(self, destination, type, payload, correlation=None):
        await self.by_context[destination].send(destination, type, payload, correlation)


class EventsForOrchestration(EventsInMemory):
    def __init__(self):
        super().__init__()
        self.drive = None

    async def publish(self, event, correlation=None):
        await super().publish(event, correlation)
        if event.type in ("SeatsReserved", "ReservationRejected"):
            await self.drive.execute(event.type, event.kind, event.payload(), correlation or event.purchase_id)


def build(callbacks, configuration, purchases=None):
    purchases, events = purchases or PurchasesInMemory(), EventsForOrchestration()
    acl = GrpcMovieManagement()
    drive = None

    async def on_answer(type, kind, payload, correlation):
        await drive.execute(type, kind, payload, correlation)

    commands = CommandsByCall(payments=PaymentsByCallback(), tickets=GrpcIssuance(on_answer))
    drive = DrivePurchase(RepositoryInMemory(), purchases, commands, AgendaInMemory(),
                              ConfirmPurchase(purchases, events), CompletePurchase(purchases, events),
                              CancelPurchase(purchases, events))
    events.drive = drive
    http.routes(CreatePurchase(purchases, events, acl), ReserveSeats(purchases, events, acl), drive,
               callbacks, configuration)
    return drive
