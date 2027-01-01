from __future__ import annotations

from request_driven.stubs import ListShowtimesReply, ListShowtimesRequest, MovieManagementServicer, MovieManagementStub, Showtime, channel, grpc


# [book:rd_grpc_server]
class MovieManagementService(MovieManagementServicer):
    def __init__(self, movie_management):
        self.movie_management = movie_management

    async def ListShowtimes(self, request, context):
        metadata = dict(context.invocation_metadata())
        showtimes = await self.movie_management.list(request.movie_id, request.data,
                                                correlation=metadata.get("x-correlation-id"),
                                                deadline=context.time_remaining())
        return ListShowtimesReply(showtimes=[Showtime(id=s.id, screen=s.screen, start=s.start, price=s.price)
                                           for s in showtimes])


async def serve(movie_management):
    server = grpc.aio.server()
    server.add_insecure_port("[::]:50051")
    from our_cinema_pb2_grpc import add_Movie_Management_Servicer_to_server
    add_Movie_Management_Servicer_to_server(MovieManagementService(movie_management), server)
    await server.start(); await server.wait_for_termination()
# [/book:rd_grpc_server]


# [book:rd_grpc_customer]
async def list_showtimes(movie_id: str, data: str, correlation: str, remaining: float):
    async with channel("movie_management") as ch:
        response = await MovieManagementStub(ch).ListShowtimes(
            ListShowtimesRequest(movie_id=movie_id, data=data),
            metadata=[("x-correlation-id", correlation)],
            timeout=remaining)
    return list(response.showtimes)
# [/book:rd_grpc_customer]
