ROUTES = {
    ("GET", "/v1/showtimes/{id}/seats"): ("command", "GetAvailableSeats"),
    ("POST", "/v1/showtimes/{id}/reservations"): ("command", "ReserveSeats"),
    ("POST", "/v1/sales"): ("command", "CreatePurchase"),
    ("GET", "/v1/sales/{id}"): ("command", "GetPurchaseStatus"),
    ("GET", "/v1/sales/{id}/payment"): ("command", "GetPaymentStatus"),
    ("GET", "/v1/sales/{id}/tickets"): ("command", "GetTickets"),
    ("POST", "/v1/sales/{id}/cancellation"): ("command", "CancelPurchase"),
}


def route_signal(method: str, route: str, payload: dict, correlationid: str) -> dict:
    kind, type = ROUTES[(method, route)]
    return {"kind": kind, "type": type, "data": payload, "correlationid": correlationid}
