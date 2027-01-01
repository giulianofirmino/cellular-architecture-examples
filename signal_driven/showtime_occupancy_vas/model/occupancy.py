from __future__ import annotations

from dataclasses import dataclass

from signals import Signal


@dataclass(frozen=True)
class Occupancy:
    places: int = 0
    purchases: int = 0


# [book:sd_places]
PLACES = {
    "TicketsIssued": lambda d: len(d["tickets"]),
    "TicketCanceled": lambda d: -1,
}
# [/book:sd_places]

# [book:sd_event_aggregation]
OCCUPANCY_CALCULATED = Signal(
    "OccupancyCalculated",
    "A showtime's occupancy changed: occupied places and purchases with issued tickets.",
    schemas={"V1": {"type": "object", "required": ["showtimeId", "places", "purchases"],
                    "properties": {"showtimeId": {"type": "string"}, "places": {"type": "integer"},
                                   "purchases": {"type": "integer"}}}},
)
# [/book:sd_event_aggregation]
