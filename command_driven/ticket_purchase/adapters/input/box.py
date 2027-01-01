from __future__ import annotations

from common.boxes import Boxes, Senders, failure_message
from common.web import json_loads
from our_cinema.ticket_purchase.application import DrivePurchase, CreatePurchase, ReserveSeats

SOURCE = "ticket-purchase-msrv"
RESPONSES = "ticket-purchase.inbound"


class UnknownCommand(Exception):
    ...

class PurchaseBox:
    def __init__(self, create: CreatePurchase, reserve: ReserveSeats, drive: DrivePurchase, boxes: Boxes,
                 senders: Senders):
        self.create, self.reserve, self.drive, self.boxes = create, reserve, drive, boxes
        self.senders = senders

    # [book:128]
    # [book:138]
    async def handle(self, m: dict) -> None:
        if m["kind"] != "command":
            await self.handle_response(m)
        else:
            await self.handle_command(m)

    async def handle_command(self, m: dict) -> None:
        self.senders.store(m)
        await self.execute_command(m["type"], m["data"], m["correlationid"])

    async def handle_response(self, m: dict) -> None:
        await self.drive.execute(m["type"], "error" if m["kind"] == "error" else "event", m["data"],
                                     correlation=m["correlationid"], message_id=m["id"])
    # [/book:138]
    # [/book:128]

    async def execute_command(self, type, d, c):
        if type == "CreatePurchase":
            await self.create.execute(d["customerId"], d["showtimeId"], cpf=d.get("cpf"), correlation=c, purchase_id=d["purchaseId"])
        elif type == "ReserveSeats":
            await self.reserve.execute(d["purchaseId"], d["seats"], d.get("halves", 0), correlation=c)
        else:
            raise UnknownCommand(type)

    # [book:139a]
    async def declare(self, channel) -> None:
        await channel.declare_queue("ticket-purchase.inbound", durable=True, arguments={"x-max-priority": 1})
        await channel.set_qos(prefetch_count=20)
    # [/book:139a]

    async def execute(self, channel) -> None:
        input = await channel.declare_queue("ticket-purchase.inbound", durable=True, arguments={"x-max-priority": 1})
        async with input.iterator() as messages:
            async for received in messages:
                async with received.process():
                    m = json_loads(received.body)
                    try:
                        await self.handle(m)
                    except Exception as failure:
                        await self.boxes.send("ticket-purchase.inbound.dlq", failure_message(m, failure, SOURCE))
