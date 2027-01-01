from __future__ import annotations

from uuid import uuid4

from common.pending import pending
from common.web import Request, app, http, json, response

TM = "http://transaction-manager"
PURCHASES = "http://ticket-purchase"
CART = "http://shopping-cart"
transactions = pending("transactions", "Transaction Manager table: the global transaction and the registered parts")
database = pending("database", "psycopg connection with the service's own database")


# [book:ms_transacional_coordenador]
async def buy(purchase: dict, payment: dict) -> None:
    gtrid = (await http.post(f"{TM}/transactions")).json()["id"]
    header = {"Transaction": gtrid}
    try:
        (await http.post(f"{PURCHASES}/purchases", json=purchase, headers=header)).raise_for_status()
        (await http.post(f"{CART}/payments", json=payment, headers=header)).raise_for_status()
    except Exception:
        await http.post(f"{TM}/transactions/{gtrid}/undo")
        raise
    await http.post(f"{TM}/transactions/{gtrid}/confirm")
# [/book:ms_transacional_coordenador]


# [book:ms_transacional_service]
@app.post("/purchases")
async def create_purchase(req: Request):
    gtrid, c = req.headers["Transaction"], req.json()
    xid = database.xid(1, gtrid, "ticket-purchase")
    database.tpc_begin(xid)
    database.execute("INSERT INTO purchases (id, showtime_id, customer_id) VALUES (%s, %s, %s)",
                  (c["id"], c["showtimeId"], c["customerId"]))
    for seat in c["seats"]:
        database.execute("INSERT INTO seats (showtime_id, seat, purchase_id) VALUES (%s, %s, %s)",
                      (c["showtimeId"], seat, c["id"]))
    database.tpc_prepare()
    await http.post(f"{TM}/transactions/{gtrid}/parts", json={"service": PURCHASES})
    return response(201)


@app.post("/transactions/{gtrid}/{decision}")
async def close_part(req: Request):
    xid = database.xid(1, req.params["gtrid"], "ticket-purchase")
    database.tpc_commit(xid) if req.params["decision"] == "confirm" else database.tpc_rollback(xid)
    return response(204)
# [/book:ms_transacional_service]


# [book:ms_transacional_tm]
@app.post("/transactions")
async def start(req: Request):
    gtrid = str(uuid4())
    await transactions.write({"id": gtrid, "status": "open", "parts": []})
    return json({"id": gtrid}, 201)


@app.post("/transactions/{gtrid}/parts")
async def record_part(req: Request):
    await transactions.add_part(req.params["gtrid"], req.json()["service"])
    return response(204)


@app.post("/transactions/{gtrid}/confirm")
async def confirm(req: Request):
    t = await transactions.get(req.params["gtrid"])
    await transactions.change(t["id"], "confirming")
    for service in t["parts"]:
        await http.post(f"{service}/transactions/{t['id']}/confirm")
    await transactions.change(t["id"], "confirmed")
    return response(204)


@app.post("/transactions/{gtrid}/undo")
async def undo(req: Request):
    t = await transactions.get(req.params["gtrid"])
    await transactions.change(t["id"], "undoing")
    for service in t["parts"]:
        await http.post(f"{service}/transactions/{t['id']}/undo")
    await transactions.change(t["id"], "undone")
    return response(204)
# [/book:ms_transacional_tm]
