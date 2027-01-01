from __future__ import annotations

from signals import Signal

# [book:sd_parts]
PARTS = {
    "PurchaseCreated":       ("purchaseId", "purchase",       lambda d: {"customer": d["customerId"], "cpf": d.get("cpf"),
                                                                   "showtime": d["showtimeId"]}),
    "SeatsReserved": ("purchaseId", "seats",     lambda d: {"seats": d["seats"], "amount": d["amount"]}),
    "PaymentApproved":  ("purchaseId", "payment",    lambda d: {"status": "APPROVED", "paymentId": d["paymentId"]}),
    "PaymentDeclined":  ("purchaseId", "payment",    lambda d: {"status": "REJECTED", "reason": d.get("reason")}),
    "TicketsIssued":  ("purchaseId", "tickets",    lambda d: {"codes": d["tickets"]}),
    "PurchaseCanceled":    ("purchaseId", "cancellation", lambda d: {"reason": d.get("reason")}),
}
# [/book:sd_parts]

# [book:sd_enrich]
GET_SHOWTIME = Signal(
    "GetShowtime",
    "Looks up the movie, the screen and the time of a showtime.",
    schemas={"V1": {"type": "object", "required": ["showtimeId"],
                    "properties": {"showtimeId": {"type": "string"}}}},
    produces=("Showtime",),
    contextgroup="Schedule",
)


def showtime(d: dict) -> dict:
    return {"movie": d.get("movie"), "screen": d.get("screen"), "start": d.get("start")}
# [/book:sd_enrich]

# [book:sd_complexo]
PURCHASE_CONSOLIDATED = Signal(
    "PurchaseConsolidated",
    "The purchase is complete: showtime, seats, approved payment and issued tickets.",
    schemas={"V1": {"type": "object", "required": ["purchaseId", "movie", "screen", "start", "seats", "tickets"],
                    "properties": {"purchaseId": {"type": "string"}, "movie": {"type": "string"},
                                   "screen": {"type": "string"}, "start": {"type": "string"},
                                   "seats": {"type": "array"}, "tickets": {"type": "array"},
                                   "suspicion": {"type": "boolean"}}}},
)
# [/book:sd_complexo]

# [book:sd_complete]
PRESENT = {"showtime": {"$exists": True}, "seats": {"$exists": True}, "payment.status": "APPROVED",
             "tickets": {"$exists": True}, "issuedAt": {"$exists": False}}
# [/book:sd_complete]


def complete(purchase: dict) -> bool:
    return ("showtime" in purchase and "seats" in purchase and "tickets" in purchase
            and purchase.get("payment", {}).get("status") == "APPROVED" and "issuedAt" not in purchase)


def status(purchase: dict) -> str:
    if "cancellation" in purchase:
        return "CANCELED"
    if "tickets" in purchase:
        return "COMPLETED"
    payment = purchase.get("payment", {}).get("status")
    if payment:
        return "PAID" if payment == "APPROVED" else "PAYMENT_DECLINED"
    return "RESERVED" if "seats" in purchase else "CREATED"


# [book:sd_summary]
def summary(purchase: dict) -> dict:
    showtime = purchase.get("showtime", {})
    return {"purchaseId": purchase["_id"], "status": status(purchase), "suspicion": purchase.get("suspicion", False),
            "movie": showtime.get("movie"), "screen": showtime.get("screen"), "start": showtime.get("start"),
            "seats": purchase.get("seats", {}).get("seats", []),
            "tickets": purchase.get("tickets", {}).get("codes", [])}
# [/book:sd_summary]
