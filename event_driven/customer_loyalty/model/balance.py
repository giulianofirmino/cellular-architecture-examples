from __future__ import annotations


# [book:event_reduction]
def reduce(balance: int, type: str, data: dict) -> int:
    match type:
        case "PointsAccrued":  return balance + data["points"]
        case "PointsRedeemed":  return balance - data["points"]
        case _:                   return balance
# [/book:event_reduction]
