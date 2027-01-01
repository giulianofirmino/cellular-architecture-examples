from __future__ import annotations

from datetime import datetime, timezone

from common.kafka import producer

try:
    from pymongo.errors import DuplicateKeyError
except ImportError:
    DuplicateKeyError = Exception

from ...model.view import COMPLETE


class ViewsMongo:
    def __init__(self, purchase_view):
        self.view = purchase_view

    # [book:93]
    async def update(self, purchase_id, source, fields, version):
        try:
            await self.view.update_one(
                {"_id": purchase_id, f"version.{source}": {"$not": {"$gte": version}}},
                {"$set": {source: fields, f"version.{source}": version}},
                upsert=True)
        except DuplicateKeyError:
            pass
    # [/book:93]

    # [book:94]
    async def close_if_complete(self, purchase_id) -> bool:
        result = await self.view.update_one(
            {"_id": purchase_id, **COMPLETE},
            {"$set": {"issuance": {"event": "IssuanceReadyTickets", "em": datetime.now(timezone.utc)}}})
        return result.modified_count == 1
    # [/book:94]


class CompositionPublisher:
    def __init__(self, purchase_view):
        self.view = purchase_view

    # [book:95]
    async def issue(self, doc):
        await producer.send_and_wait("purchases.issuance-ready", key=doc["_id"],
                                     value={"purchaseId": doc["_id"], **doc["purchase"], **doc["seats"],
                                            "payment": doc["payment"]})
        await self.view.update_one({"_id": doc["_id"]}, {"$set": {"issuance.issuedAt": datetime.now(timezone.utc)}})

    async def execute(self):
        async for doc in self.view.find({"issuance": {"$exists": True}, "issuance.issuedAt": {"$exists": False}}):
            await self.issue(doc)
        async with self.view.watch([{"$match": {"updateDescription.updatedFields.issuance": {"$exists": True}}}],
                                    full_document="updateLookup") as changes:
            async for change in changes:
                await self.issue(change["fullDocument"])
    # [/book:95]
