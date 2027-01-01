import os

from common.pending import pending

try:
    import grpc
    from our_cinema_pb2 import (ApprovePaymentRequest, FetchShowtimeRequest, PurchaseReply, CreatePurchaseRequest,  # noqa: F401
                                  IssueTicketsReply, IssueTicketsRequest, ListShowtimesReply,
                                  ListShowtimesRequest, PaymentReply, Showtime)
    from our_cinema_pb2_grpc import (CartStub, PurchasesServicer, PurchasesStub, IssuanceServicer,  # noqa: F401
                                       IssuanceStub, MovieManagementServicer, MovieManagementStub, ShowtimesStub)
except ImportError:
    grpc = pending("grpc", "pip install grpcio")
    _g = "generate the stubs: python -m grpc_tools.protoc (see proto/our_cinema.proto)"
    ApprovePaymentRequest = FetchShowtimeRequest = PurchaseReply = IssueTicketsReply = pending("pb2", _g)
    CreatePurchaseRequest = pending("pb2", _g)
    IssueTicketsRequest = ListShowtimesReply = ListShowtimesRequest = PaymentReply = Showtime = pending("pb2", _g)
    CartStub = PurchasesStub = IssuanceStub = MovieManagementStub = ShowtimesStub = pending("pb2_grpc", _g)
    PurchasesServicer = IssuanceServicer = MovieManagementServicer = object

ADDRESSES = {
    "movie_management": os.environ.get("GRPC_MOVIE_MANAGEMENT", "movie-management:50051"),
    "purchases": os.environ.get("GRPC_TICKET_PURCHASE", "ticket-purchase:50051"),
    "cart": os.environ.get("GRPC_SHOPPING_CART", "shopping-cart:50051"),
    "issuance": os.environ.get("GRPC_TICKET_ISSUANCE", "ticket-issuance:50051"),
    "showtimes": os.environ.get("GRPC_SHOWTIMES", "movie-management:50051"),
}


def channel(service: str):
    return grpc.aio.insecure_channel(ADDRESSES[service])
