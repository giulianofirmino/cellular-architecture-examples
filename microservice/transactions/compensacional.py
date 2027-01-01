from __future__ import annotations

from common.web import http

PURCHASES = "http://ticket-purchase"
CART = "http://shopping-cart"


# [book:ms_compensacional]
async def buy(purchase: dict, payment: dict) -> None:
    r = await http.post(f"{PURCHASES}/purchases", json=purchase,
                        headers={"Idempotency-Key": purchase["id"]})
    r.raise_for_status()
    r = await http.post(f"{CART}/payments", json={**payment, "purchaseId": purchase["id"]},
                        headers={"Idempotency-Key": purchase["id"]})
    if r.status_code >= 400:
        await http.post(f"{PURCHASES}/purchases/{purchase['id']}/cancellation",
                        json={"reason": "payment declined"},
                        headers={"Idempotency-Key": f"cancel:{purchase['id']}"})
        r.raise_for_status()
# [/book:ms_compensacional]
