from __future__ import annotations


# [book:ed_aggregation]
async def aggregate_occupancy(mongo, showtime_id: str) -> None:
    await mongo.cinema.ticket_event.aggregate([
        {"$match": {"showtime_id": showtime_id}},
        {"$group": {"_id": "$showtime_id",
                    "tickets": {"$sum": {"$cond": [{"$eq": ["$type", "TicketIssued"]}, 1, -1]}}}},
        {"$set": {"calculatedAt": "$$NOW"}},
        {"$merge": {"into": "occupancies", "whenMatched": "merge", "whenNotMatched": "insert"}},
    ]).to_list(None)
# [/book:ed_aggregation]


# [book:ed_aggregation_publish]
async def publish_occupancies(mongo, producer):
    changes = [{"$match": {"operationType": {"$in": ["insert", "update"]},
                            "updateDescription.updatedFields.publishedAt": {"$exists": False}}}]
    async with mongo.cinema.occupancies.watch(changes, full_document="updateLookup") as stream:
        async for m in stream:
            o = m["fullDocument"]
            await producer.send_and_wait("showtime-occupancy.outbound", key=o["_id"].encode(),
                                         value={"showtimeId": o["_id"], "tickets": o["tickets"]})
            await mongo.cinema.occupancies.update_one({"_id": o["_id"]}, {"$set": {"publishedAt": o["calculatedAt"]}})
# [/book:ed_aggregation_publish]
