from __future__ import annotations

from datetime import datetime, timedelta, timezone

from common.pending import pending
from common.web import Request, app, http, json, response

flows = pending("flows", "repository of flows by correlationId: write, get, update and stopped(since)")
PM = "https://process-manager.ourcinema.internal"
BFF = "https://bff.ourcinema.internal/callbacks/purchases"


# [book:rd_pm_steps]
STEPS = [
    ("ReserveSeats", "http://ticket-purchase/v1/purchases/{purchaseId}/reservation"),
    ("ApprovePayment", "http://shopping-cart/v1/payments"),
    ("IssueTickets", "http://ticket-issuance/v1/issuances"),
]


async def call(flow: dict, i: int) -> None:
    step, url = STEPS[i]
    flow["steps"].append({"step": step, "status": "CALL", "em": now()})
    await flows.update(flow)
    await http.post(url.format(**flow["payload"]), json=flow["payload"], headers={
        "X-Correlation-Id": flow["id"], "Idempotency-Key": f"{flow['id']}:{step}",
        "X-Callback-Url": f"{PM}/callbacks/{flow['id']}/{step}"})
# [/book:rd_pm_steps]


# [book:rd_pm_callbacks]
@app.post("/v1/flows/purchase")
async def start(req: Request):
    flow = {"id": req.headers["X-Correlation-Id"], "payload": req.json(), "steps": [], "status": "IN_PROGRESS"}
    await flows.write(flow)
    await call(flow, 0)
    return json({"flow": flow["id"]}, status=202)


@app.post("/callbacks/{id}/{step}")
async def on_complete(req: Request):
    flow, step, r = await flows.get(req.params["id"]), req.params["step"], req.json()
    current = flow["steps"][-1]
    if current["step"] != step or current["status"] != "CALL":
        return response(204)
    current.update(status="COMPLETED" if r["ok"] else "FAILED", em=now(), detail=r)
    i = [e for e, _ in STEPS].index(step)
    if not r["ok"] or i == len(STEPS) - 1:
        flow["status"] = "COMPLETED" if r["ok"] else f"FAILED_AT_{step}"
        await flows.update(flow)
        await http.post(BFF, json={"flow": flow["id"], "status": flow["status"]})
    else:
        await call(flow, i + 1)
    return response(204)


@app.get("/v1/flows/{id}")
async def where_this(req: Request):
    return json(await flows.get(req.params["id"]))
# [/book:rd_pm_callbacks]


# [book:rd_pm_stopped]
async def verify_stopped() -> None:
    for flow in await flows.stopped(since=datetime.now(timezone.utc) - timedelta(minutes=5)):
        current = flow["steps"][-1]
        await http.post(BFF, json={"flow": flow["id"], "status": f"STOPPED_AT_{current['step']}"})
# [/book:rd_pm_stopped]


def now() -> str:
    return datetime.now(timezone.utc).isoformat()
