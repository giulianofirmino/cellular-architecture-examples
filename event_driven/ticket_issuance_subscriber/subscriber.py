from __future__ import annotations

from common.kafka import consumer
from request_driven.stubs import IssuanceStub, IssueTicketsRequest, grpc


# [book:115]
async def execute():
    issuance = IssuanceStub(grpc.aio.insecure_channel("ticket-issuance:50051"))
    async for msg in consumer("shopping-cart.outbound", group="ticket-issuance-subscriber"):
        event = msg.value
        if event["type"] != "PaymentApproved":
            continue
        await issuance.IssueTickets(IssueTicketsRequest(purchase_id=event["data"]["purchaseId"]),
                                      metadata=[("x-correlation-id", event["correlationid"])])
# [/book:115]
