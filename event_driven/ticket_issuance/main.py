from __future__ import annotations

from common.events import EventsInKafka
from common.kafka import producer
from our_cinema.ticket_issuance.application import CancelTickets, IssueTickets

from .adapters.input.consumers import PurchaseConsumer, PaymentConsumer
from .adapters.output.showtimes import ReservationsPostgres
from our_cinema.ticket_issuance.application.choreography import CancelAfterRefund, IssueAfterPayment, StoreReservation


def build(db, maps, processed):
    events = EventsInKafka(producer, "ticket-issuance.outbound", "ticket-issuance-msrv")
    reservations = ReservationsPostgres(db)
    issue = IssueAfterPayment(reservations, IssueTickets(maps, events))
    cancel = CancelAfterRefund(CancelTickets(maps, events))
    return PurchaseConsumer(StoreReservation(reservations)), PaymentConsumer(issue, cancel, processed)
