from __future__ import annotations

# [book:93]
PARTS = {
    "PurchaseCreated":      ("purchase",    lambda d: {"customer": d["customerId"], "showtime": d["showtimeId"],
                                                  "seats": d["seats"], "amount": d["amount"]}),
    "PaymentApproved": ("payment", lambda d: {"status": "APPROVED", "amount": d["amount"]}),
}
# [/book:93]

# [book:94]
COMPLETE = {"purchase": {"$exists": True}, "seats": {"$exists": True},
            "payment.status": "APPROVED",
            "issuance": {"$exists": False}}
# [/book:94]
