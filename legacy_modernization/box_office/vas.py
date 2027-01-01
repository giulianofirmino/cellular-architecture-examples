from collections import defaultdict


class SalesLookup:
    interests = ("PurchaseCompleted", "PurchaseCanceled")

    def __init__(self):
        self.sales = {}

    def on_receive(self, type: str, payload: dict) -> None:
        self.sales[payload["purchaseId"]] = {"status": "completed" if type == "PurchaseCompleted" else "canceled", **payload}


class ShowtimeOccupancy:
    interests = ("SeatsReserved", "SeatsReleased")

    def __init__(self):
        self.occupied = defaultdict(set)

    def on_receive(self, type: str, payload: dict) -> None:
        seats = set(payload["seats"])
        if type == "SeatsReserved":
            self.occupied[payload["showtimeId"]] |= seats
        else:
            self.occupied[payload["showtimeId"]] -= seats
