from common.boxes import command
from common.channels import consume, publish
from common.web import app, response

CHECKOUT_WEBHOOK = "https://checkout.ourcinema.internal/callbacks/responses"

SOURCE = "interactions"


def checkout_responses(update):
    # [book:293]
    @app.post("/callbacks/responses")
    async def on_answer(req):
        r = req.json()
        await update.execute(r["data"]["purchaseId"], r["type"], r["correlationid"])
        return response(204)
    # [/book:293]


class DomainDelivery:
    # [book:294]
    async def reserve_seats(self, purchase_id, seats, correlation):
        await publish("ticket-checkout.outbound", command("ReserveSeats", {"purchaseId": purchase_id, "seats": seats},
                                                    correlation, SOURCE, CHECKOUT_WEBHOOK))
    # [/book:294]


class DomainIntelligence:
    # [book:295]
    async def reserve_seats(self, purchase_id, seats, correlation=None):
        await publish("ticket-purchase.inbound", command("ReserveSeats", {"purchaseId": purchase_id, "seats": seats},
                                                  correlation, SOURCE, "service.inbound"))
    # [/book:295]


class IntelligenceIntelligence:
    # [book:296]
    async def fetch(self, message, correlation):
        await publish("knowledge.inbound", {**command("KnowledgeQuestion", {"question": message}, correlation, SOURCE,
                                                          "service.inbound"),
                                                "kind": "question"})
    # [/book:296]
