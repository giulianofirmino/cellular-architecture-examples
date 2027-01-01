from __future__ import annotations

from signals import Cell, Signal, SignalClient

from ..application import CurrentOccupancy
from ..model.occupancy import OCCUPANCY_CALCULATED

# [book:sd_cell_occupancy]
CELL = (Cell.named("showtime-occupancy").in_group("Schedule")
              .emits("ShowtimeOccupancy", OCCUPANCY_CALCULATED)
              .interested_in("TicketsIssued", "TicketCanceled")
              .interested_in("GetShowtimeOccupancy"))
# [/book:sd_cell_occupancy]


async def connect() -> SignalClient:
    return await SignalClient.connect(CELL)


def receive(signals: SignalClient, signal_store, current_occupancy: CurrentOccupancy) -> None:
    # [book:sd_occupancy_receive]
    async def store(s: Signal) -> None:
        showtime = s.get("showtimeId") or await signal_store.purchase_showtime(s.get("purchaseId"))
        await signal_store.store(s, showtime)

    signals.on("TicketsIssued", store)
    signals.on("TicketCanceled", store)

    async def get(c: Signal) -> None:
        occupancy = await current_occupancy.execute(c.get("showtimeId"))
        await signals.emit(Signal.result("ShowtimeOccupancy", correlationid=c.correlationid,
                                         data={"showtimeId": c.get("showtimeId"), "places": occupancy.places,
                                               "purchases": occupancy.purchases}))

    signals.on("GetShowtimeOccupancy", get)
    # [/book:sd_occupancy_receive]
    signals.start()


# [book:sd_propagate_aggregation]
async def propagate(signals: SignalClient, signal_store) -> None:
    async for r in signal_store.new_aggregations():
        await signals.emit(Signal.event("OccupancyCalculated", correlationid=r["_id"],
                                        data={"showtimeId": r["_id"], "places": r["places"], "purchases": r["purchases"]}))
        await signal_store.mark_issued(r["_id"], r["aggregatedAt"])
# [/book:sd_propagate_aggregation]


async def build(db):
    import asyncio
    from .mongo import SignalsMongo
    signals, signal_store = await connect(), SignalsMongo(db)
    receive(signals, signal_store, CurrentOccupancy(signal_store))
    asyncio.create_task(propagate(signals, signal_store))
    return signals
