from __future__ import annotations

from common.boxes import Boxes, Senders, failure_message
from our_cinema.shopping_cart.application import ApprovePayment, RefundPayment
from our_cinema.shopping_cart.model import PaymentDeclined

SOURCE = "shopping-cart-msrv"


class UnknownCommand(Exception):
    pass


class CartBox:
    def __init__(self, approve: ApprovePayment, refund: RefundPayment, results, boxes: Boxes,
                 senders: Senders):
        self.approve, self.refund, self.results, self.boxes = approve, refund, results, boxes
        self.senders = senders

    # [book:136]
    # [book:134b]
    async def handle(self, cmd: dict, headers: dict) -> None:
        self.senders.store(cmd)
        # [so:134b]
        # [/so]
        # [sem:136]
        if headers.get("final") == "true":
            return await self.results.publish(PaymentDeclined(cmd["data"]["purchaseId"], "", "TECHNICAL_FAILURE",
                                                                    "persistent technical failure"), cmd["correlationid"])
        # [/sem]
        # [omit@134b]
        handlers = {
            "ApprovePayment":  lambda d: self.approve.execute(d["purchaseId"], d["amount"], key=cmd["id"],
                                                                 correlation=cmd["correlationid"]),
            "RefundPayment": lambda d: self.refund.execute(d["purchaseId"], cmd["correlationid"]),
        }
        try:
            if cmd["type"] not in handlers:
                raise UnknownCommand(cmd["type"])
            await handlers[cmd["type"]](cmd["data"])
        except Exception as failure:
            await self.boxes.send("shopping-cart.inbound.dlq", failure_message(cmd, failure, SOURCE))
        # [/omit]
    # [/book:134b]
    # [/book:136]

    async def execute(self, channel) -> None:
        from common.web import json_loads
        queue = await channel.declare_queue("shopping-cart.inbound", durable=True)
        async with queue.iterator() as messages:
            async for m in messages:
                async with m.process():
                    cmd = json_loads(m.body)
                    await self.handle(cmd, cmd.get("headers", {}))
