from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from common.channels import consume, publish
from our_cinema.ticket_issuance.application import IssueTickets

SOURCE = "ticket-issuance-msrv"


def failure(error: Exception, msg: dict) -> dict:
    return {"specversion": "1.0", "kind": "failure", "type": f"{msg['type']}NotProcessed", "id": str(uuid4()),
            "source": SOURCE, "time": datetime.now(timezone.utc).isoformat(), "correlationid": msg["correlationid"],
            "datacontenttype": "application/json", "data": {"failureDetails": {"code": type(error).__name__, "message": str(error),
                                        "retryable": getattr(error, "temporary", False)},
                     "originalMessage": msg}}


def handler(issue: IssueTickets):
    # [book:179]
    @consume("ticket-issuance.inbound")
    async def on_receive(msg):
        try:
            d = msg["data"]
            await issue.execute(d["purchaseId"], d["showtimeId"], d["seats"], msg["correlationid"])
        except Exception as error:
            await publish("ticket-issuance.inbound.dls", failure(error, msg))
    # [/book:179]
    return on_receive
