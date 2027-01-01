from __future__ import annotations

from common.pending import pending
from common.web import Request, app, json_dumps, response

notifications = pending("notifications", "subscription to the customer's notifications, starting from an id (async iterator)")


# [book:st_sse]
@app.get("/v1/notifications")
async def notify(req: Request):
    since = req.headers.get("Last-Event-ID")

    async def events():
        async for n in notifications.customer(req.customer_id, since=since):
            yield f"id: {n['id']}\nevent: {n['type']}\ndata: {json_dumps(n['payload'])}\n\n"
    return response(200, events(), {"Content-Type": "text/event-stream", "Cache-Control": "no-cache"})
# [/book:st_sse]
