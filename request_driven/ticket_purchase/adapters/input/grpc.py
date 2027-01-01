from __future__ import annotations

from our_cinema.common.model import BusinessRule
from our_cinema.ticket_purchase.application import CreatePurchase, ReserveSeats
from request_driven.stubs import PurchaseReply, PurchasesServicer, grpc

from ..output.movie_management import remaining_deadline


# [book:47]
class PurchasesService(PurchasesServicer):
    # [omit]
    def __init__(self, create: CreatePurchase, reserve: ReserveSeats):
        self.create, self.reserve = create, reserve

    # [/omit]
    async def Create(self, request, context):
        remaining_deadline.set(context.time_remaining())
        try:
            purchase = await self.create.execute(request.customer_id, request.showtime_id)
            # [omit]
            purchase = await self.reserve.execute(purchase.id, list(request.seats))
            # [/omit]
        except BusinessRule as refusal:
            await context.abort(grpc.StatusCode.FAILED_PRECONDITION, str(refusal))
        return PurchaseReply(id=purchase.id, status=purchase.status.value, amount=purchase.amount.cents)
# [/book:47]
