import os

from common.channels import consume, publish
from common.web import http

PURCHASES = os.environ.get("PURCHASES", "http://ticket-purchase")
SERVICE = os.environ.get("SERVICE", "http://customer-service")
LIMIT = float(os.environ.get("RISK_LIMIT", "0.8"))


class DeliveryDelivery:
    # [book:287]
    async def notify(self, purchase_id, status, correlation):
        await publish("ui-notifications.inbound", {"kind": "event", "type": "PurchaseUpdated", "correlationid": correlation,
                                                   "data": {"purchaseId": purchase_id, "status": status}})
    # [/book:287]


# [book:288]
class DomainDelivery:
    async def reserve_seats(self, purchase_id, seats):
        await http.post(f"{PURCHASES}/purchases/{purchase_id}/seats", json={"seats": seats})


def projection_checkout(project):
    consume("ticket-checkout.inbound", lambda e: project.execute(e["data"]["purchaseId"], e["type"], e["correlationid"]))
# [/book:288]


# [book:289]
class IntelligenceDelivery:
    async def ask(self, conversation_id, text, correlation):
        await http.post(f"{SERVICE}/conversations/{conversation_id}/questions", json={"text": text},
                        headers={"correlationid": correlation})


def agent_responses(conversations):
    @consume("ticket-checkout.inbound")
    async def on_receive(r):
        if r["kind"] == "answer" and r["type"] == "CustomerServiceAnswer":
            await conversations.show(r["correlationid"], r["data"]["text"])
# [/book:289]


def saga_by_events(drive):
    # [book:290]
    consume("ticket-purchase.outbound", lambda e: drive.execute(e["type"], e["kind"], e["data"], e["correlationid"], e["id"]))
    # [/book:290]


def purchase_reacts_to_risk(suspend):
    # [book:291]
    @consume("risk.outbound")
    async def on_receive_risk(e):
        if e["data"]["score"] > LIMIT:
            await suspend.execute(e["data"]["purchaseId"], "HIGH_RISK")
    # [/book:291]


def agent_follows_to_purchase(conversations):
    # [book:292]
    consume("ticket-purchase.outbound", lambda e: conversations.record(e["data"]["purchaseId"], e["type"]))
    # [/book:292]
