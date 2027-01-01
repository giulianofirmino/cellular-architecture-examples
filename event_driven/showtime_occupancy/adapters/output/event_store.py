from __future__ import annotations

from datetime import datetime, timezone

from common.eventstore import NotFoundError, StreamState, payload, new_event
from common.kafka import producer

from ...model.occupancy import Occupancy


class ShowtimeEventsInEventStore:
    def __init__(self, eventstore):
        self.eventstore = eventstore

    # [book:91]
    async def last_snapshot(self, showtime_id):
        try:
            for event in await self.eventstore.get_stream(f"showtime-{showtime_id}-occupancy", backwards=True, limit=1):
                d = payload(event)
                return Occupancy(**d["occupancy"]), d["review"]
        except NotFoundError:
            pass
        return None

    async def since(self, showtime_id, review):
        # [omit]
        try:
            events = await self.eventstore.get_stream(f"showtime-{showtime_id}",
                                                       stream_position=review + 1 if review >= 0 else None)
        except NotFoundError:
            return []
        # [/omit]
        return [(e.type, payload(e), e.stream_position) for e in events]

    async def write_snapshot(self, showtime_id, occupancy, review):
        await self.eventstore.append_to_stream(f"showtime-{showtime_id}-occupancy", current_version=StreamState.ANY,
            events=new_event("OccupancyCalculated", {"showtimeId": showtime_id, "occupancy": occupancy.__dict__,
                                                     "review": review,
                                                     "calculatedAt": datetime.now(timezone.utc).isoformat()}))
    # [/book:91]


# [book:92]
async def publish_occupancies(eventstore, checkpoints):
    last = await checkpoints.find_one({"_id": "occupancy-publisher"})
    snapshots = await eventstore.subscribe_to_all(
        commit_position=last["position"] if last else None,
        filter_include=[r"OccupancyCalculated"])

    async for event in snapshots:
        data = payload(event)
        await producer.send_and_wait("showtime-occupancy.outbound", key=str(data["showtimeId"]), value=data)
        await checkpoints.update_one({"_id": "occupancy-publisher"},
                                     {"$set": {"position": event.commit_position}}, upsert=True)
# [/book:92]
