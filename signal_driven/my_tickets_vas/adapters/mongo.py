from __future__ import annotations

try:
    from pymongo.errors import DuplicateKeyError
except ImportError:
    DuplicateKeyError = Exception

from datetime import datetime, timezone

from ..model.view import PRESENT, summary


class ViewMongo:
    def __init__(self, db):
        self.db = db

    # [book:sd_compose]
    async def compose(self, purchase_id, part, fields, version):
        try:
            await self.db.purchases.update_one(
                {"_id": purchase_id, f"version.{part}": {"$not": {"$gte": version}}},
                {"$set": {part: fields, f"version.{part}": version}},
                upsert=True)
        except DuplicateKeyError:
            pass

    async def enrich(self, showtime_id, fields):
        await self.db.purchases.update_many({"purchase.showtime": showtime_id},
                                          {"$set": {"showtime": fields}})

    async def mark_suspicion(self, cpf):
        await self.db.purchases.update_many({"purchase.cpf": cpf}, {"$set": {"suspicion": True}})

    # [/book:sd_compose]

    # [book:sd_read]
    async def summary(self, purchase_id) -> dict | None:
        purchase = await self.db.purchases.find_one({"_id": purchase_id})
        return summary(purchase) if purchase else None
    # [/book:sd_read]

    # [book:sd_observar]
    async def complete(self):
        async for purchase in self.db.purchases.find(PRESENT):
            yield purchase
        changes = [{"$match": {"operationType": {"$in": ["insert", "update", "replace"]},
                                **{f"fullDocument.{k}": v for k, v in PRESENT.items()}}}]
        async with self.db.purchases.watch(changes, full_document="updateLookup") as stream:
            async for m in stream:
                yield m["fullDocument"]

    async def mark_issued(self, purchase_id):
        await self.db.purchases.update_one({"_id": purchase_id}, {"$set": {"issuedAt": datetime.now(timezone.utc)}})
    # [/book:sd_observar]
