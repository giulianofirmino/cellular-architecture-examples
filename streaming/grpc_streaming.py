from __future__ import annotations

from common.pending import pending

try:
    import grpc
    from streaming_pb2 import SeatMap, Occupancy, Summary, ShowtimeId
    from streaming_pb2_grpc import ShowtimesServicer, ShowtimesStub
except ImportError:
    grpc = pending("grpc", "pip install grpcio")
    SeatMap = Occupancy = Summary = ShowtimeId = ShowtimesStub = pending("pb2", "generate the stubs")
    ShowtimesServicer = object

showtimes = pending("showtimes", "showtimes read model: occupancy(id) and changes(id)")
turnstiles = pending("turnstiles", "use case that validates a ticket at the turnstile")
seats = pending("seats", "use case that holds and releases seats")


# [book:st_grpc_server]
class Showtimes(ShowtimesServicer):
    async def FollowOccupancy(self, request, context):
        async for o in showtimes.changes(request.id):
            yield Occupancy(showtime_id=request.id, available=o["available"], occupied=o["occupied"])

    async def SendReads(self, reads, context):
        valid = rejected = 0
        async for read in reads:
            if await turnstiles.validate(read.ticket, read.turnstile):
                valid += 1
            else:
                rejected += 1
        return Summary(valid=valid, rejected=rejected)

    async def ChooseSeats(self, choices, context):
        async for e in choices:
            occupied = await (seats.hold if e.hold else seats.release)(e.showtime_id, e.seat)
            yield SeatMap(showtime_id=e.showtime_id, occupied=occupied)
# [/book:st_grpc_server]


# [book:st_grpc_customer]
async def showtime_dashboard(stub: ShowtimesStub, showtime_id: str) -> None:
    async for o in stub.FollowOccupancy(ShowtimeId(id=showtime_id)):
        print(f"{showtime_id}: {o.occupied} occupied, {o.available} available")


async def send_reads(stub: ShowtimesStub, reads) -> Summary:
    return await stub.SendReads(reads)
# [/book:st_grpc_customer]
