from __future__ import annotations

import json

from common.kafka import producer
from common.pending import pending

tokens = pending("tokens", "where the reader stores the last resume token: get and store")
SOURCE, TOPIC = "ticket-purchase-msrv", "ticket-purchase.outbound"
TYPES = {("CREATED", None): "PurchaseCreated", ("CONFIRMED", "CREATED"): "PurchaseConfirmed", ("CANCELED", "CONFIRMED"): "PurchaseCanceled"}


# [book:cdc_change_streams]
async def read(purchases) -> None:
    async with purchases.watch(
            [{"$match": {"operationType": {"$in": ["insert", "update", "replace"]}}}],
            full_document="updateLookup",
            full_document_before_change="whenAvailable",
            resume_after=await tokens.get()) as stream:
        async for change in stream:
            after, before = change["fullDocument"], change.get("fullDocumentBeforeChange") or {}
            type = TYPES.get((after["status"], before.get("status")))
            if type:
                event = {"specversion": "1.0", "kind": "event", "type": type,
                          "id": change["_id"]["_data"],
                          "source": SOURCE, "time": change["wallTime"].isoformat(),
                          "correlationid": after["correlationId"], "datacontenttype": "application/json",
                          "data": {"purchaseId": after["_id"], **{k: v for k, v in after.items() if k != "_id"}}}
                await producer.send_and_wait(TOPIC, key=after["_id"], value=json.dumps(event, default=str))
            await tokens.store(stream.resume_token)
# [/book:cdc_change_streams]
