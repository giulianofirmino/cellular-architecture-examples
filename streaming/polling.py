from __future__ import annotations

import asyncio

from common.pending import pending
from common.web import Request, app, http, json

purchases = pending("purchases", "purchases read model: get and changed(purchase_id, version)")
BFF = "https://bff.ourcinema.com.br"


# [book:st_short_polling]
async def follow_short(purchase_id: str) -> dict:
    while True:
        purchase = (await http.get(f"{BFF}/v1/purchases/{purchase_id}")).json()
        if purchase["status"] != "PROCESSING":
            return purchase
        await asyncio.sleep(3)
# [/book:st_short_polling]


# [book:st_long_polling]
@app.get("/v1/purchases/{id}/changes")
async def changes(req: Request):
    purchase_id, version = req.params["id"], int(req.query.get("after", "0"))
    try:
        await asyncio.wait_for(purchases.changed(purchase_id, version), timeout=30)
    except asyncio.TimeoutError:
        return json(None, status=204)
    return json(await purchases.get(purchase_id))


async def follow_long(purchase_id: str) -> dict:
    version = 0
    while True:
        r = await http.get(f"{BFF}/v1/purchases/{purchase_id}/changes", params={"after": version}, timeout=35)
        if r.status == 200:
            purchase, version = r.json(), r.json()["version"]
            if purchase["status"] != "PROCESSING":
                return purchase
# [/book:st_long_polling]
