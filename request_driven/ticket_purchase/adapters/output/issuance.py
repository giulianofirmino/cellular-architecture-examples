from __future__ import annotations

from common.resilience import com_retry
from request_driven.stubs import IssuanceStub, IssueTicketsRequest, channel, grpc


class GrpcIssuance:
    def __init__(self, on_answer):
        self.stub = IssuanceStub(channel("issuance"))
        self.on_answer = on_answer

    # [book:38]
    async def send(self, destination: str, type: str, payload: dict, correlation: str | None = None) -> None:
        purchase_id = payload["purchaseId"]
        metadata = [("idempotency-key", f"issue-tickets-{purchase_id}"), ("x-correlation-id", correlation)]
        request = IssueTicketsRequest(purchase_id=purchase_id, showtime_id=payload["showtimeId"], seats=payload["seats"])
        # [book:39]
        # [so:39]
        # [/so:39]
        try:
            response = await com_retry(lambda: self.stub.IssueTickets(request, metadata=metadata, timeout=2.0))
        except grpc.aio.AioRpcError as error:
            if error.code() != grpc.StatusCode.FAILED_PRECONDITION:
                raise
            # [omit: business refusal: becomes IssuanceRejected for the orchestration]
            return await self.on_answer("IssuanceRejected", "error", {"purchaseId": purchase_id,
                                           "code": "SEATS_UNAVAILABLE", "message": error.details()}, correlation)
            # [/omit]
        # [/book:39]
        await self.on_answer("TicketsIssued", "event",
                                {"purchaseId": purchase_id, "tickets": list(response.tickets)}, correlation)
    # [/book:38]
