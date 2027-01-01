from __future__ import annotations

from common.boxes import Boxes, Senders, ResponsesToSender
from common.channels import consume, publish
from common.events import EventsInChannel, EventsInKafka
from common.kafka import producer
from common.signals import EventsAsSignals
from common.web import app, in_background, http, json, response
from our_cinema.ticket_purchase.application import CancelShowtimePurchases, ReserveSeats
from our_cinema.memory import EventsInMemory

SOURCE = "ticket-purchase-cell"


def request_driven(purchases, movies):
    reserve = ReserveSeats(purchases, EventsInMemory(), movies)

    # [book:206]
    @app.post("/purchases/{id}/seats")
    async def reserve_seats(req):
        purchase = await reserve.execute(req.params["id"], req.json()["seats"])
        return json({"id": purchase.id, "status": purchase.status.value, "amount": purchase.amount.cents})
    # [/book:206]

    # [book:207]
    @app.post("/purchases/{id}/seats/requests")
    async def request_reservation(req):
        request = req.json()
        async def reserve_and_warn():
            purchase = await reserve.execute(req.params["id"], request["seats"])
            await http.post(request["callbackUrl"], json={"purchaseId": purchase.id, "status": purchase.status.value})
        in_background(reserve_and_warn())
        return response(202)
    # [/book:207]


def event_driven(purchases, movies):
    # [book:208]
    events = EventsInKafka(producer, "ticket-purchase.outbound", SOURCE)
    reserve = ReserveSeats(purchases, events, movies)
    cancel_showtime = CancelShowtimePurchases(purchases, events)

    @app.post("/purchases/{id}/seats")
    async def reserve_seats(req):
        await reserve.execute(req.params["id"], req.json()["seats"])
        return response(202)

    @consume("movie-management.outbound")
    async def on_receive(e):
        if e["type"] == "ShowtimeCanceled":
            await cancel_showtime.execute(e["data"]["showtimeId"], e["correlationid"])
    # [/book:208]


def command_driven(purchases, movies, channel):
    # [book:209]
    senders = Senders()
    results = ResponsesToSender(Boxes(channel), senders, SOURCE)
    reserve = ReserveSeats(purchases, results, movies)

    @consume("ticket-purchase.inbound")
    async def on_receive(cmd):
        senders.store(cmd)
        if cmd["type"] == "ReserveSeats":
            await reserve.execute(cmd["data"]["purchaseId"], cmd["data"]["seats"], correlation=cmd["correlationid"])
    # [/book:209]


def message_driven(purchases, movies):
    # [book:210]
    reserve = ReserveSeats(purchases, EventsInChannel(publish, "ticket-purchase.outbound", SOURCE), movies)

    @consume("ticket-purchase.inbound")
    async def on_receive(cmd):
        if cmd["type"] == "ReserveSeats":
            await reserve.execute(cmd["data"]["purchaseId"], cmd["data"]["seats"], correlation=cmd["correlationid"])
    # [/book:210]


def signal_driven(purchases, movies, signals):
    # [book:211]
    reserve = ReserveSeats(purchases, EventsAsSignals(signals), movies)
    signals.on("ReserveSeats",
               lambda cmd: reserve.execute(cmd.get("purchaseId"), cmd.get("seats"), correlation=cmd.correlationid))
    # [/book:211]
