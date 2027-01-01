from __future__ import annotations

# [book:new_bff_projection]
STATUS = {"PurchaseConfirmed": "TICKETS_AWAITING", "TicketsIssued": "COMPLETED",
            "IssuanceRejected": "REJECTED", "PurchaseCanceled": "CANCELED"}
# [/book:new_bff_projection]
PROCESSING = "PROCESSING"
