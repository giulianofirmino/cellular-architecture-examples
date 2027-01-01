from __future__ import annotations

from signals import Cell, Signal, SignalClient

from ..model.view import PURCHASE_CONSOLIDATED, GET_SHOWTIME, PARTS, summary, showtime

# [book:sd_vas_cell]
CELL = (Cell.named("purchase-query").in_group("Sales")
              .emits(PURCHASE_CONSOLIDATED, "PurchaseSummary", GET_SHOWTIME)
              .interested_in(*PARTS)
              .interested_in("Showtime")
              .interested_in("FraudDetected")
              .interested_in("GetPurchaseSummary"))
# [/book:sd_vas_cell]


async def connect() -> SignalClient:
    return await SignalClient.connect(CELL)


def receive(signals: SignalClient, view) -> None:
    # [book:sd_vas_enrich]
    async def request_showtime(showtime_id: str, correlationid: str) -> None:
        await signals.emit(Signal.command("GetShowtime", correlationid=correlationid,
                                          data={"showtimeId": showtime_id}))

    async def receive_showtime(r: Signal) -> None:
        await view.enrich(r.get("showtimeId"), showtime(r.data))

    signals.on("Showtime", receive_showtime)
    # [/book:sd_vas_enrich]

    # [book:sd_vas_compose]
    async def compose(s: Signal) -> None:
        key, part, fields = PARTS[s.type]
        await view.compose(s.get(key), part, fields(s.data), s.time)
        if s.type == "PurchaseCreated":
            await request_showtime(s.get("showtimeId"), s.correlationid)

    for type in PARTS:
        signals.on(type, compose)
    signals.on("FraudDetected", lambda s: view.mark_suspicion(s.get("cpf")))
    # [/book:sd_vas_compose]

    # [book:sd_vas_get]
    async def get(c: Signal) -> None:
        await signals.emit(Signal.result("PurchaseSummary", correlationid=c.correlationid,
                                         data=await view.summary(c.get("purchaseId")) or {"purchaseId": c.get("purchaseId")}))

    signals.on("GetPurchaseSummary", get)
    # [/book:sd_vas_get]
    signals.start()


# [book:sd_propagate]
async def propagate(signals: SignalClient, view) -> None:
    async for purchase in view.complete():
        await signals.emit(Signal.event("PurchaseConsolidated", correlationid=purchase["_id"], data=summary(purchase)))
        await view.mark_issued(purchase["_id"])
# [/book:sd_propagate]


async def build(db):
    import asyncio
    from .mongo import ViewMongo
    signals, view = await connect(), ViewMongo(db)
    receive(signals, view)
    asyncio.create_task(propagate(signals, view))
    return signals
