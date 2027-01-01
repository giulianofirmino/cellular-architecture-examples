# [book:170]
def enrich(purchase: dict, customer: dict) -> dict:
    return {**purchase, "name": customer.get("name"), "email": customer.get("email")}
# [/book:170]
