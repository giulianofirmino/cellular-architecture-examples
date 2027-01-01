from __future__ import annotations

from common.pending import pending
from common.web import Request, app, http, response

TM = "http://transaction-manager"
open = pending("open", "the connections with an open transaction, per global transaction, in the service's memory")
pool = pending("pool", "psycopg connection pool with the service's own database")


# [book:ms_sequencial_service]
@app.post("/purchases")
async def create_purchase(req: Request):
    gtrid, c = req.headers["Transaction"], req.json()
    connection = pool.getconn()
    connection.execute("INSERT INTO purchases (id, showtime_id, customer_id) VALUES (%s, %s, %s)",
                    (c["id"], c["showtimeId"], c["customerId"]))
    for seat in c["seats"]:
        connection.execute("INSERT INTO seats (showtime_id, seat, purchase_id) VALUES (%s, %s, %s)",
                        (c["showtimeId"], seat, c["id"]))
    open[gtrid] = connection
    await http.post(f"{TM}/transactions/{gtrid}/parts", json={"service": "http://ticket-purchase"})
    return response(201)


@app.post("/transactions/{gtrid}/{decision}")
async def close_part(req: Request):
    connection = open.pop(req.params["gtrid"])
    connection.commit() if req.params["decision"] == "confirm" else connection.rollback()
    pool.putconn(connection)
    return response(204)
# [/book:ms_sequencial_service]
