import os

from common.web import http

URL = {n: os.environ.get(n, f"http://{n.lower().replace('_', '-')}") for n in
       ("MOVIE_BROWSING", "UI_NOTIFICATIONS", "PURCHASES", "CHECKOUT", "SERVICE", "SAGA", "FRAUD_DETECTION", "KNOWLEDGE")}
LIMIT = float(os.environ.get("RISK_LIMIT", "0.8"))


class DeliveryDelivery:
    # [book:280]
    async def schedule(self, movie_id):
        return (await http.get(f"{URL['MOVIE_BROWSING']}/schedule/{movie_id}")).json()

    async def notify(self, purchase_id, status):
        await http.post(f"{URL['UI_NOTIFICATIONS']}/notifications", json={"purchaseId": purchase_id, "status": status})
    # [/book:280]


class DomainDelivery:
    # [book:281]
    async def reserve_seats(self, purchase_id, seats):
        await http.post(f"{URL['PURCHASES']}/purchases/{purchase_id}/seats",
                        json={"seats": seats, "callbackUrl": f"{URL['CHECKOUT']}/webhooks/purchases"})
    # [/book:281]


class IntelligenceDelivery:
    # [book:282]
    async def serve(self, customer_id, message):
        return (await http.post(f"{URL['SERVICE']}/service",
                                json={"customerId": customer_id, "message": message})).json()["response"]
    # [/book:282]


class DomainDomain:
    # [book:283]
    async def reserve_seats(self, purchase_id, seats):
        await http.post(f"{URL['PURCHASES']}/purchases/{purchase_id}/seats",
                        json={"seats": seats, "callbackUrl": f"{URL['SAGA']}/webhooks/steps"})
    # [/book:283]


class IntelligenceDomain:
    # [book:284]
    async def create_purchase_if_safe(self, cpf, purchase):
        score = (await http.post(f"{URL['FRAUD_DETECTION']}/risk", json={"cpf": cpf})).json()["score"]
        if score < LIMIT:
            await http.post(f"{URL['PURCHASES']}/purchases", json=purchase)
    # [/book:284]


class DomainIntelligence:
    # [book:285]
    async def reserve_seats(self, purchase_id, seats, correlation=None):
        await http.post(f"{URL['PURCHASES']}/purchases/{purchase_id}/seats", json={"seats": seats})
    # [/book:285]


class IntelligenceIntelligence:
    # [book:286]
    async def passages(self, message):
        return (await http.get(f"{URL['KNOWLEDGE']}/knowledge", params={"question": message})).json()
    # [/book:286]
