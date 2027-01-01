# [book:167]
DESTINATIONS = {"PurchaseApproved": "ticket-issuance.inbound", "PurchaseCanceled": "shopping-cart.inbound"}


def destination(event: dict) -> str:
    return DESTINATIONS.get(event["type"], "purchases_not_routed")
# [/book:167]
