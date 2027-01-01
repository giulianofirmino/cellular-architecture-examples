from __future__ import annotations

from common.events import envelope
from common.kafka import producer
from common.web import json_dumps, json_loads
from our_cinema.common.ports import VersionConflict
from our_cinema.ticket_purchase.model import Purchase

SOURCE = "ticket-purchase-msrv"


async def _write_purchase(cx, purchase: Purchase) -> None:
    r = await cx.execute(
        "INSERT INTO purchase (id, customer_id, showtime_id, status, version) VALUES ($1, $2, $3, $4, $5 + 1) "
        "ON CONFLICT (id) DO UPDATE SET status = $4, version = $5 + 1 WHERE purchase.version = $5",
        purchase.id, purchase.customer_id, purchase.showtime_id, purchase.status.value, purchase.version)
    if r.endswith(" 0"):
        raise VersionConflict(purchase.id)


class PurchasesWithOutbox:
    def __init__(self, pool):
        self.pool = pool

    # [book:69]
    async def save(self, purchase: Purchase) -> None:
        async with self.pool.acquire() as cx, cx.transaction():
            r = await cx.execute(
                "INSERT INTO purchase (id, customer_id, showtime_id, status, version) VALUES ($1, $2, $3, $4, $5 + 1) "
                "ON CONFLICT (id) DO UPDATE SET status = $4, version = $5 + 1 WHERE purchase.version = $5",
                purchase.id, purchase.customer_id, purchase.showtime_id, purchase.status.value, purchase.version)
            if r.endswith(" 0"):
                raise VersionConflict(purchase.id)
            for event in purchase.pending_events:
                e = envelope(event, SOURCE)
                await cx.execute(
                    "INSERT INTO outbox (id, aggregate_id, type, topic, key, payload) VALUES ($1, $2, $3, $4, $5, $6)",
                    e["id"], purchase.id, e["type"], "ticket-purchase.outbound", purchase.id, json_dumps(e))
        purchase.version += 1
    # [/book:69]


class PublisherOutbox:
    def __init__(self, pool):
        self.pool = pool

    # [book:70]
    async def publish_pending(self) -> int:
        pending = await self.pool.fetch(
            "SELECT * FROM outbox WHERE published_at IS NULL ORDER BY created_at LIMIT 100")
        for e in pending:
            await producer.send_and_wait(e["topic"], key=e["key"], value=json_loads(e["payload"]))
            await self.pool.execute("UPDATE outbox SET published_at = now() WHERE id = $1", e["id"])
        return len(pending)
    # [/book:70]


class PurchasesForCdc:
    def __init__(self, pool):
        self.pool = pool

    # [book:71]
    async def save(self, purchase: Purchase) -> None:
        async with self.pool.acquire() as cx:
            await _write_purchase(cx, purchase)
        purchase.version += 1
    # [/book:71]


class DeadlinesPostgres:
    def __init__(self, pool):
        self.pool = pool

    # [book:118]
    async def schedule(self, correlation: str, purchase_id: str, em) -> None:
        await self.pool.execute("INSERT INTO deadline (purchase_id, correlation, expires_at) VALUES ($1, $2, now() + $3)",
                                purchase_id, correlation, em)
    # [/book:118]

    async def overdue(self) -> list[dict]:
        return await self.pool.fetch(
            "SELECT p.purchase_id, p.correlation FROM deadline p JOIN purchase c ON c.id = p.purchase_id "
            "WHERE p.expires_at < now() AND c.status IN ('CREATED', 'SEATS_RESERVED')")
