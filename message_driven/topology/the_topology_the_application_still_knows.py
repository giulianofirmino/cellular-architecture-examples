# context: Router
# [book]
TOPOLOGY += [
    Router("purchase-created-for-frauds", origin="ticket-purchase.outbound",
           routes={"PurchaseCreated": "fraud-detection.inbound"}),
]
# [/book]
