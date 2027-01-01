from __future__ import annotations

import json as _json

from common.pending import pending
from common.web import Request, app, http, response

TM = "http://transaction-manager"
database = pending("database", "psycopg connection with the service's own database")


# [book:ms_restauracional_service]
@app.post("/purchases")
async def create_purchase(req: Request):
    gtrid, c = req.headers["Transaction"], req.json()
    keys = [f"seats:{c['showtimeId']}:{a}" for a in c["seats"]]
    lock = await http.post(f"{TM}/transactions/{gtrid}/locks", json={"keys": keys})
    lock.raise_for_status()
    with database.transaction():
        database.execute("INSERT INTO purchases (id, showtime_id, customer_id) VALUES (%s, %s, %s)",
                      (c["id"], c["showtimeId"], c["customerId"]))
        for seat in c["seats"]:
            database.execute("INSERT INTO seats (showtime_id, seat, purchase_id) VALUES (%s, %s, %s)",
                          (c["showtimeId"], seat, c["id"]))
        database.execute("INSERT INTO undo_log (gtrid, undo) VALUES (%s, %s)",
                      (gtrid, _json.dumps([["DELETE FROM seats WHERE purchase_id = %s", [c["id"]]],
                                           ["DELETE FROM purchases WHERE id = %s", [c["id"]]]])))
    await http.post(f"{TM}/transactions/{gtrid}/parts", json={"service": "http://ticket-purchase"})
    return response(201)


@app.post("/transactions/{gtrid}/{decision}")
async def close_part(req: Request):
    gtrid = req.params["gtrid"]
    with database.transaction():
        if req.params["decision"] == "undo":
            for (undo,) in database.execute("SELECT undo FROM undo_log WHERE gtrid = %s", (gtrid,)):
                for sql, args in _json.loads(undo):
                    database.execute(sql, args)
        database.execute("DELETE FROM undo_log WHERE gtrid = %s", (gtrid,))
    return response(204)
# [/book:ms_restauracional_service]
