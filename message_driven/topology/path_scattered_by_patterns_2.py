# context: uuid4
# [book]
def translate(purchase: dict) -> dict:
    return {"kind": "command", "type": "IssueTickets", "id": str(uuid4()),
            "correlationid": purchase["correlationid"],
            "key": purchase["key"], "data": {"purchaseId": purchase["data"]["purchaseId"]}}
# [/book]
