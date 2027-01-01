from __future__ import annotations

import asyncio
from uuid import uuid4

from common.channels import consume, publish
from common.web import Request, app, json

RESPONSES = "ticket-purchase.outbound.checkout-7"
waiting: dict[str, asyncio.Future] = {}


# [book:rcp_reply]
@app.post("/v1/purchases/{id}/confirmation")
async def confirm(req: Request):
    correlation = str(uuid4())
    waiting[correlation] = asyncio.get_running_loop().create_future()
    await publish("ticket-purchase.inbound", {"kind": "command", "type": "ConfirmPurchase", "correlationid": correlation,
                                       "replyto": RESPONSES, "data": {"purchaseId": req.params["id"]}})
    try:
        response = await asyncio.wait_for(waiting[correlation], timeout=3.0)
        return json(response["data"], status=409 if response["kind"] == "error" else 200)
    except asyncio.TimeoutError:
        return json({"status": "PROCESSING", "correlationId": correlation}, status=202)
    finally:
        waiting.pop(correlation, None)


@consume(RESPONSES)
async def on_answer(msg):
    if (future := waiting.get(msg["correlationid"])) and not future.done():
        future.set_result(msg)
# [/book:rcp_reply]
