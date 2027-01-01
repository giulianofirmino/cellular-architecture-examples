from common.boxes import command
from common.channels import consume, publish

SOURCE = "interactions"


class DeliveryDelivery:
    # [book:297]
    async def notify(self, purchase_id, status, correlation):
        await publish("ticket-checkout.outbound", {"kind": "event", "type": "PurchaseUpdated", "correlationid": correlation,
                                             "data": {"purchaseId": purchase_id, "status": status}})
    # [/book:297]


# [book:298]
class DomainDelivery:
    async def reserve_seats(self, purchase_id, seats, correlation):
        await publish("ticket-checkout.outbound", command("ReserveSeats", {"purchaseId": purchase_id, "seats": seats},
                                                    correlation, SOURCE))


def projection_checkout(project):
    consume("ticket-checkout.inbound", lambda e: project.execute(e["data"]["purchaseId"], e["type"], e["correlationid"]))
# [/book:298]


class IntelligenceDelivery:
    # [book:299]
    async def serve(self, customer_id, conversation_id, text, correlation):
        await publish("ticket-checkout.outbound", {**command("CustomerServiceQuestion", {
            "customerId": customer_id, "conversationId": conversation_id, "text": text}, correlation, SOURCE), "kind": "question"})
    # [/book:299]


def risk_purchase_translator():
    # [book:300]
    @consume("ticket-purchase.outbound")
    async def translate(e):
        if e["type"] == "PurchaseCreated":
            await publish("risk.inbound", command("CalculateRisk", {"purchaseId": e["data"]["purchaseId"],
                                                                      "cpf": e["data"]["cpf"]}, e["correlationid"], SOURCE))
    # [/book:300]


class DomainIntelligence:
    # [book:301]
    async def reserve_seats(self, purchase_id, seats, correlation=None):
        await publish("service.outbound", command("ReserveSeats", {"purchaseId": purchase_id, "seats": seats},
                                                       correlation, SOURCE))
    # [/book:301]


# [book:302]
class IntelligenceIntelligence:
    async def fetch(self, message, correlation):
        await publish("service.outbound", {**command("KnowledgeQuestion", {"question": message}, correlation, SOURCE),
                                                "kind": "question"})


def knowledge_found(context):
    @consume("service.inbound")
    async def on_receive(e):
        if e["type"] == "KnowledgeResponse":
            await context.add(e["correlationid"], e["data"]["passages"])
# [/book:302]
