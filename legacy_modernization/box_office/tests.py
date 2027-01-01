from legacy_modernization.box_office.bfmf_routes import route_signal
from legacy_modernization.box_office.sagas import CANCELLATION, SALE
from legacy_modernization.box_office.vas import SalesLookup, ShowtimeOccupancy


def main() -> None:
    assert route_signal("POST", "/v1/sales", {"showtimeId": "s1"}, "c1")["type"] == "CreatePurchase"
    assert SALE.next("PurchaseCreated") == "ApprovePayment"
    assert SALE.next("PurchaseCompleted") is None
    assert SALE.compensations["PaymentDeclined"] == ["ReleaseSeats", "CancelPurchase"]
    assert CANCELLATION.next("PaymentRefunded") == "ReleaseSeats"
    occupancy, sales = ShowtimeOccupancy(), SalesLookup()
    occupancy.on_receive("SeatsReserved", {"showtimeId": "s1", "seats": ["F7", "F8"]})
    occupancy.on_receive("SeatsReleased", {"showtimeId": "s1", "seats": ["F8"]})
    assert occupancy.occupied["s1"] == {"F7"}
    sales.on_receive("PurchaseCompleted", {"purchaseId": "v1"})
    assert sales.sales["v1"]["status"] == "completed"
    print("box_office: ok")


if __name__ == "__main__":
    main()
