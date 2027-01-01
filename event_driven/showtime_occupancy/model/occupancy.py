from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Occupancy:
    tickets: int = 0
    revenue: int = 0


# [book:91]
def reduce(occupancy: Occupancy, type: str, data: dict) -> Occupancy:
    match type:
        case "TicketsIssued":  return Occupancy(occupancy.tickets + len(data["tickets"]),
                                                   occupancy.revenue + data.get("amount", 0))
        case "TicketCanceled":  return Occupancy(occupancy.tickets - 1, occupancy.revenue - data.get("amount", 0))
        case _:                    return occupancy
# [/book:91]
