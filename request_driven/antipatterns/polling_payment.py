import asyncio

from common.web import http

SHOPPING_CART = "http://shopping-cart.ourcinema.internal"


async def wait_payment(payment_id, on_complete):
    # [book:21]
    while True:
        payment = (await http.get(f"{SHOPPING_CART}/payments/{payment_id}")).json()
        if payment["status"] != "PENDING":
            await on_complete(payment)
            break
        await asyncio.sleep(2)
    # [/book:21]
