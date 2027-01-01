from __future__ import annotations

from common.boxes import AgendaInBox, Boxes, CommandsInBoxes, Senders, ResponsesToSender
from our_cinema.ticket_purchase.application import (CancelPurchase, CompletePurchase, DrivePurchase,
                                                        ConfirmPurchase, CreatePurchase, ReserveSeats)

from .adapters.input.box import RESPONSES, SOURCE, PurchaseBox


def build(channel, purchases, processes, movie_management):
    boxes, senders = Boxes(channel), Senders()
    responses = ResponsesToSender(boxes, senders, SOURCE)
    drive = DrivePurchase(processes, purchases, CommandsInBoxes(boxes, SOURCE, RESPONSES),
                              AgendaInBox(boxes, RESPONSES, SOURCE),
                              ConfirmPurchase(purchases, responses), CompletePurchase(purchases, responses),
                              CancelPurchase(purchases, responses))
    return PurchaseBox(CreatePurchase(purchases, responses, movie_management),
                         ReserveSeats(purchases, responses, movie_management), drive, boxes, senders)
