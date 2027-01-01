# [book:164]
def for_charge(purchase: dict) -> dict:
    return {"orderId": purchase["purchaseId"], "amount": purchase["amount"], "eventType": "PurchaseApproved"}
# [/book:164]
