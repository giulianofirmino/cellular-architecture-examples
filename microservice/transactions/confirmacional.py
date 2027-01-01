from __future__ import annotations

from common.web import http

PURCHASES = "http://ticket-purchase"
CART = "http://shopping-cart"


# [book:ms_confirmacional]
async def buy(purchase: dict, payment: dict) -> None:
    reservations = []
    try:
        r = await http.post(f"{PURCHASES}/seat-reservations", json=purchase)
        r.raise_for_status(); reservations.append(r.headers["Location"])
        r = await http.post(f"{CART}/pre-authorizations", json=payment)
        r.raise_for_status(); reservations.append(r.headers["Location"])
    except Exception:
        for reservation in reservations:
            await http.delete(reservation)
        raise
    for reservation in reservations:
        await http.put(reservation)
# [/book:ms_confirmacional]
