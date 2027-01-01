from __future__ import annotations

from datetime import datetime, timezone

from our_cinema.ticket_issuance.application import IssueTickets
from request_driven.stubs import IssuanceServicer, IssueTicketsReply, grpc


# [book:37]
def idempotent(processed, next):
    async def link(request, context):
        key = dict(context.invocation_metadata()).get("idempotency-key")
        if not key:
            await context.abort(grpc.StatusCode.INVALID_ARGUMENT, "idempotency-key required")
        previous = await processed.fetch(key)
        if previous:
            return previous.response
        response = await next(request, context)
        await processed.save(key=key, response=response, em=datetime.now(timezone.utc))
        return response
    return link


def issue(use_case: IssueTickets):
    async def link(request, context):
        tickets = await use_case.execute(request.purchase_id, request.showtime_id, list(request.seats),
                                               correlation=dict(context.invocation_metadata()).get("x-correlation-id"))
        if not tickets:
            await context.abort(grpc.StatusCode.FAILED_PRECONDITION, "SEATS_UNAVAILABLE")
        return IssueTicketsReply(tickets=tickets)
    return link


class IssuanceService(IssuanceServicer):
    def __init__(self, processed, use_case: IssueTickets):
        self.IssueTickets = idempotent(processed, issue(use_case))
# [/book:37]
