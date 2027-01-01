from __future__ import annotations

import asyncio

from common.kafka import consumer
from our_cinema.ticket_purchase.application import CancelShowtimePurchases, ConfirmPurchase, ExpirePurchase

from ..output.postgres import DeadlinesPostgres


class Expirer:
    def __init__(self, deadlines: DeadlinesPostgres, expire: ExpirePurchase):
        self.deadlines, self.expire = deadlines, expire

    # [book:119]
    async def execute(self):
        while True:
            for deadline in await self.deadlines.overdue():
                await self.expire.execute(deadline["purchase_id"], deadline["correlation"])
            await asyncio.sleep(60)
    # [/book:119]


async def react(confirm: ConfirmPurchase, cancel_showtime: CancelShowtimePurchases):
    async for msg in consumer(["shopping-cart.outbound", "movie-management.outbound"], group="ticket-purchase"):
        e = msg.value
        if e["type"] == "PaymentApproved":
            await confirm.execute(e["data"]["purchaseId"], e["correlationid"])
        elif e["type"] == "ShowtimeCanceled":
            await cancel_showtime.execute(e["data"]["showtimeId"], e["correlationid"])
