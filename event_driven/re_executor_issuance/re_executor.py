from __future__ import annotations

import asyncio

from common.kafka import consumer
from request_driven.stubs import IssuanceStub, IssueTicketsRequest, grpc

MAX_ATTEMPTS = 5


# [book:85]
async def execute(pending):
    issuance = IssuanceStub(grpc.aio.insecure_channel("ticket-issuance:50051"))
    async for msg in consumer("ticket-issuance.outbound.dls", group="re-executor-issuance"):
        failure = msg.value
        details, original = failure["data"]["failureDetails"], failure["data"]["originalEvent"]
        attempts, resolved = details["attempts"], False
        while details["retryable"] and attempts < MAX_ATTEMPTS:
            await asyncio.sleep(2 ** attempts)
            attempts += 1
            try:
                await issuance.IssueTickets(
                    IssueTicketsRequest(purchase_id=original["data"]["purchaseId"]),
                    metadata=[("x-correlation-id", original["correlationid"]),
                              ("idempotency-key", original["id"])])
                resolved = True
                break
            except grpc.aio.AioRpcError as error:
                if error.code() not in (grpc.StatusCode.UNAVAILABLE, grpc.StatusCode.DEADLINE_EXCEEDED):
                    break
        if not resolved:
            await pending.record(failure, attempts)
# [/book:85]
