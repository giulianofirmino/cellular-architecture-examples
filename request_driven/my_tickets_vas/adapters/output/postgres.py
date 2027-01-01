from __future__ import annotations


class MyTicketsPostgres:
    def __init__(self, db):
        self.db = db

    # [book:36]
    async def customer_issued(self, customer_id: str) -> list[dict]:
        lines = await self.db.fetch(
            "SELECT * FROM my_tickets WHERE customer_id = $1 AND status = 'ISSUED' "
            "ORDER BY start_showtime DESC", customer_id)
        return [dict(line) for line in lines]
    # [/book:36]
