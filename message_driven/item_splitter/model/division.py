# [book:176]
def items(purchase: dict) -> list[dict]:
    return [{"purchase_id": purchase["id"], "item": item, "total_items": len(purchase["items"])}
            for item in purchase["items"]]
# [/book:176]
