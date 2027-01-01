import asyncio
import pathlib
import sys
from datetime import datetime, timezone

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

from our_cinema.shopping_cart.application import (ApprovePayment, RefundPayment,  # noqa: E402
                                                        RecordResult, GatewayResponse)
from our_cinema.common.ports import VersionConflict  # noqa: E402
from our_cinema.ticket_purchase.application import (CancelPurchase, CancelShowtimePurchases,  # noqa: E402
                                                        CompletePurchase, DrivePurchase, ConfirmPurchase,
                                                        CreatePurchase, ReserveSeats, ShowtimeNotFound)
from our_cinema.ticket_purchase.model import SeatsUnavailable, Purchase  # noqa: E402
from our_cinema.common.model import Money  # noqa: E402
from our_cinema.ticket_issuance.application import CancelTickets, IssueTickets  # noqa: E402
from our_cinema.movie_management.application import RegisterMovie, CancelShowtime, ScheduleShowtime  # noqa: E402
from our_cinema.movie_management.model import Screen  # noqa: E402
from our_cinema.memory import (AgendaInMemory, CommandsInMemory, PurchasesInMemory,  # noqa: E402
                                  EventsInMemory, MoviesInMemory, FakeGateway, LocalMovieManagement,
                                  MapsInMemory, PaymentsInMemory, ProcessedInMemory,
                                  RepositoryInMemory, ScreensInMemory, ShowtimesInMemory)

ok = 0


def check(condition, message):
    global ok
    if not condition:
        raise AssertionError(message)
    ok += 1
    print("  ok ·", message)


class Ecosystem:
    def __init__(self, reject_amounts=()):
        self.events = EventsInMemory()
        self.movies, self.showtimes = MoviesInMemory(), ShowtimesInMemory()
        self.screens = ScreensInMemory(Screen("screen-1", 4, ("F7", "F8", "F9", "F10")))
        self.purchases, self.payments, self.maps = PurchasesInMemory(), PaymentsInMemory(), MapsInMemory()
        self.gateway, self.agenda, self.commands = FakeGateway(set(reject_amounts)), AgendaInMemory(), CommandsInMemory()
        acl = LocalMovieManagement(self.showtimes)
        self.create = CreatePurchase(self.purchases, self.events, acl)
        self.reserve = ReserveSeats(self.purchases, self.events, acl)
        self.confirm = ConfirmPurchase(self.purchases, self.events)
        self.cancel = CancelPurchase(self.purchases, self.events)
        self.drive = DrivePurchase(RepositoryInMemory(), self.purchases, self.commands, self.agenda,
                                       self.confirm, CompletePurchase(self.purchases, self.events), self.cancel)
        self.approve = ApprovePayment(self.payments, self.gateway, self.events, ProcessedInMemory())
        self.refund = RefundPayment(self.payments, self.gateway, self.events)
        self.issue = IssueTickets(self.maps, self.events)
        self.register = RegisterMovie(self.movies, self.events)
        self.schedule = ScheduleShowtime(self.movies, self.screens, self.showtimes, self.events)

    async def deliver(self):
        read = 0
        while read < len(self.events.published) or self.commands.sent:
            while read < len(self.events.published):
                event, corr = self.events.published[read]
                read += 1
                if event.type in ("SeatsReserved", "ReservationRejected", "PaymentApproved",
                                   "PaymentDeclined", "TicketsIssued", "IssuanceRejected"):
                    await self.drive.execute(event.type, event.kind, event.payload(), corr)
            while self.commands.sent:
                destination, type, payload, corr = self.commands.sent.pop(0)
                if type == "ApprovePayment":
                    await self.approve.execute(payload["purchaseId"], payload["amount"], key=f"{corr}:{type}", correlation=corr)
                elif type == "IssueTickets":
                    await self.issue.execute(payload["purchaseId"], payload["showtimeId"], payload["seats"], corr)
                elif type == "RefundPayment":
                    await self.refund.execute(payload["purchaseId"], corr)


async def main():
    print("Movie Management")
    e = Ecosystem()
    movie = await e.register.execute("Sand Planet", "Lia Moreno...", 155, "14")
    showtime = await e.schedule.execute(movie.id, "screen-1", datetime(2026, 7, 2, 20, tzinfo=timezone.utc), 3000)
    check(e.events.types() == ["MovieRegistered", "ShowtimeScheduled"], "registration and scheduling publish the events")

    print("Purchase: happy path")
    purchase = await e.create.execute("customer-1", showtime.id, cpf="123", correlation="c-1")
    await e.reserve.execute(purchase.id, ["F7", "F8"], halves=1, correlation="c-1")
    await e.deliver()
    c = await e.purchases.por_id(purchase.id)
    check(c.status.value == "COMPLETED", "the purchase ends completed")
    check(c.amount == Money(4500), "one full price and one half price: R$ 45.00")
    check(e.events.types()[2:] == ["PurchaseCreated", "SeatsReserved", "PaymentApproved",
                                        "PurchaseConfirmed", "TicketsIssued", "PurchaseCompleted"],
             "the orchestration drives reservation, payment, issuance and completion")
    tickets = (await e.maps.por_id(showtime.id)).purchase(purchase.id)
    check(len(tickets) == 2 and len(e.agenda.deadlines) == 2, "two tickets issued and one deadline per step")
    check((await e.payments.purchase(purchase.id)).transaction.authorization_code.startswith("AUT-"),
             "the payment stores the transaction")

    print("Compensation: issuance rejected")
    other = await e.create.execute("customer-2", showtime.id, correlation="c-2")
    await e.reserve.execute(other.id, ["F7"], correlation="c-2")
    await e.deliver()
    check((await e.purchases.por_id(other.id)).status.value == "CANCELED", "the purchase is canceled")
    check((await e.payments.purchase(other.id)).status.value == "REFUNDED", "the payment is refunded")
    refusal = next(ev for ev, _ in e.events.published if ev.type == "IssuanceRejected")
    check(refusal.kind == "error" and refusal.code == "SEATS_UNAVAILABLE", "the refusal is a kind: error with the code")

    print("Compensation: payment declined")
    e2 = Ecosystem(reject_amounts={3000})
    s2 = await e2.schedule.execute((await e2.register.execute("X", "x", 90, "L")).id, "screen-1",
                                     datetime(2026, 7, 3, tzinfo=timezone.utc), 3000)
    c2 = await e2.create.execute("customer-3", s2.id, correlation="c-3")
    await e2.reserve.execute(c2.id, ["F9"], correlation="c-3")
    await e2.deliver()
    check((await e2.purchases.por_id(c2.id)).status.value == "CANCELED" and not e2.gateway.refunds,
             "payment refusal cancels the purchase without a refund")

    print("Model rules")
    c3 = Purchase.create("customer", "s")
    try:
        c3.reserve_seats(["F7", "F7"], Money(100))
        check(False, "repeated seat")
    except SeatsUnavailable:
        check(True, "a repeated seat is rejected")
    await e.reserve.execute((await e.create.execute("c", showtime.id)).id, ["F8", "F8"], correlation="c-4")
    check(e.events.published[-1][0].type == "ReservationRejected", "the use case turns the rule into ReservationRejected")
    try:
        await e.create.execute("c", "nonexistent-showtime")
        check(False, "nonexistent showtime")
    except ShowtimeNotFound:
        check(True, "a nonexistent showtime is rejected")

    print("Idempotency and concurrency")
    before = len(e.gateway.charges)
    await e.approve.execute(purchase.id, 4500, key="c-1:ApprovePayment", correlation="c-1")
    check(len(e.gateway.charges) == before, "the same payment command does not charge twice")
    a, b = await e.purchases.por_id(purchase.id), await e.purchases.por_id(purchase.id)
    await e.purchases.save(a)
    try:
        await e.purchases.save(b)
        check(False, "version conflict")
    except VersionConflict:
        check(True, "two writes of the same version: the second fails")
    await e.issue.execute(purchase.id, showtime.id, ["F7", "F8"])
    check(len((await e.maps.por_id(showtime.id)).purchase(purchase.id)) == 2, "reissuing the same purchase does not duplicate tickets")

    print("Asynchronous payment and webhook")
    p = await e.approve.execute("purchase-x", 1000, key="k-x", correlation="c-x", gateway_callback="http://cart/webhooks/gateway")
    check(p.status.value == "PENDING", "with a callback, the payment stays pending")
    await RecordResult(e.payments, e.events).execute(p.id, GatewayResponse(True, "AUT-1"))
    check(e.events.published[-1][0].type == "PaymentApproved", "the webhook records the result and publishes")

    print("Showtime canceled")
    c5 = await e.create.execute("c5", showtime.id)
    await CancelShowtime(e.showtimes, e.events).execute(showtime.id, "PROJECTOR_BROKEN")
    n = await CancelShowtimePurchases(e.purchases, e.events).execute(showtime.id)
    check((await e.purchases.por_id(c5.id)).status.value == "CANCELED" and n >= 1, "the purchases in progress are canceled")
    check(await CancelTickets(e.maps, e.events).execute(purchase.id) == 2, "the purchase's tickets are canceled")

    print("Event Sourcing")
    purchase_events = [(ev.type, ev.payload()) for ev, _ in e.events.published if getattr(ev, "purchase_id", None) == purchase.id
                         and ev.type.startswith(("Purchase", "Seats"))]
    rebuilt = Purchase.rebuild(purchase_events)
    original = await e.purchases.por_id(purchase.id)
    check(rebuilt.status == original.status and rebuilt.items == original.items,
             "the purchase rebuilt from the events has the same state")

    print(f"{ok} checks, all passed")


if __name__ == "__main__":
    asyncio.run(main())
