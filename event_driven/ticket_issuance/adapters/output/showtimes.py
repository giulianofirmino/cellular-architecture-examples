from __future__ import annotations

from common.web import json_dumps, json_loads


class ShowtimeCopy:
    def __init__(self, db):
        self.db = db

    # [book:new_dbps]
    async def store(self, showtime_id, screen, start):
        await self.db.execute("INSERT INTO showtime (id, screen, start) VALUES ($1, $2, $3) "
                              "ON CONFLICT (id) DO UPDATE SET screen = $2, start = $3", showtime_id, screen, start)

    async def remove(self, showtime_id):
        await self.db.execute("DELETE FROM showtime WHERE id = $1", showtime_id)
    # [/book:new_dbps]

    # [book:new_dbps_query]
    async def showtime(self, showtime_id):
        return await self.db.fetchrow("SELECT screen, start FROM showtime WHERE id = $1", showtime_id)
    # [/book:new_dbps_query]


class ReservationsPostgres:
    def __init__(self, db):
        self.db = db

    async def store(self, purchase_id, showtime_id, seats):
        await self.db.execute("INSERT INTO reservation (purchase_id, showtime_id, seats) VALUES ($1, $2, $3) "
                              "ON CONFLICT (purchase_id) DO NOTHING", purchase_id, showtime_id, json_dumps(seats))

    async def purchase(self, purchase_id):
        r = await self.db.fetchrow("SELECT showtime_id, seats FROM reservation WHERE purchase_id = $1", purchase_id)
        return r and {"showtimeId": r["showtime_id"], "seats": json_loads(r["seats"])}
