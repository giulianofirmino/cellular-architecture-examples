from __future__ import annotations

import contextvars

from our_cinema.common.model import Money
from our_cinema.ticket_purchase.application import ShowtimeForPurchase
from request_driven.stubs import FetchShowtimeRequest, ShowtimesStub, channel, grpc

remaining_deadline: contextvars.ContextVar[float | None] = contextvars.ContextVar("remaining_deadline", default=None)


class GrpcMovieManagement:
    def __init__(self):
        self.stub = ShowtimesStub(channel("showtimes"))

    async def showtime(self, showtime_id: str) -> ShowtimeForPurchase | None:
        try:
            s = await self.stub.Fetch(FetchShowtimeRequest(id=showtime_id),
                                       timeout=remaining_deadline.get() or 0.5)
        except grpc.aio.AioRpcError as error:
            if error.code() == grpc.StatusCode.NOT_FOUND:
                return None
            raise
        return ShowtimeForPurchase(s.id, Money(s.price), frozenset(), "L")
