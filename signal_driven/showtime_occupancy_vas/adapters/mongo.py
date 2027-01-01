from __future__ import annotations

from datetime import datetime, timezone

try:
    from pymongo.errors import DuplicateKeyError
except ImportError:
    DuplicateKeyError = Exception

from ..model.occupancy import PLACES, Occupancy


class SignalsMongo:
    def __init__(self, db):
        self.db = db

    # [book:sd_store]
    async def store(self, s, showtime_id):
        try:
            await self.db.signals.insert_one({"_id": s.id, "showtime": showtime_id, "purchase": s.get("purchaseId"),
                                             "type": s.type, "places": PLACES[s.type](s.data)})
        except DuplicateKeyError:
            return
        await self.aggregate(showtime_id)

    async def purchase_showtime(self, purchase_id):
        issued = await self.db.signals.find_one({"type": "TicketsIssued", "purchase": purchase_id})
        return issued and issued["showtime"]
    # [/book:sd_store]

    # [book:sd_aggregate]
    async def aggregate(self, showtime_id):
        await self.db.signals.aggregate([
            {"$match": {"showtime": showtime_id}},
            {"$group": {"_id": "$showtime",
                        "places": {"$sum": "$places"},
                        "purchases": {"$sum": {"$cond": [{"$eq": ["$type", "TicketsIssued"]}, 1, 0]}}}},
            {"$set": {"aggregatedAt": "$$NOW"}},
            {"$merge": {"into": "occupancies", "whenMatched": "merge", "whenNotMatched": "insert"}},
        ]).to_list(None)
    # [/book:sd_aggregate]

    async def occupancy(self, showtime_id) -> Occupancy | None:
        r = await self.db.occupancies.find_one({"_id": showtime_id})
        return Occupancy(r["places"], r["purchases"]) if r else None

    # [book:sd_new_aggregations]
    async def new_aggregations(self):
        pending = {"$expr": {"$or": [{"$not": ["$issuedAt"]}, {"$gt": ["$aggregatedAt", "$issuedAt"]}]}}
        async for r in self.db.occupancies.find(pending):
            yield r
        changes = [{"$match": {"operationType": {"$in": ["insert", "update", "replace"]},
                                "updateDescription.updatedFields.issuedAt": {"$exists": False}}}]
        async with self.db.occupancies.watch(changes, full_document="updateLookup") as stream:
            async for m in stream:
                yield m["fullDocument"]

    async def mark_issued(self, showtime_id, aggregated_at):
        await self.db.occupancies.update_one({"_id": showtime_id}, {"$set": {"issuedAt": aggregated_at}})
    # [/book:sd_new_aggregations]
