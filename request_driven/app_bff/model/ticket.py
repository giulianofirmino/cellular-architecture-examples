from __future__ import annotations

from datetime import datetime, timedelta


def format_short(instant: datetime) -> str:
    return instant.strftime("%d/%m, %Hh%M")


# [book:29]
def screen_ticket(i: dict) -> dict:
    start = datetime.fromisoformat(i["showtime"]["start"])
    return {
        "title": i["movie"]["title"],
        "when": format_short(start),
        "screen": i["showtime"]["screen"],
        "seat": i["seat"],
        "qrCode": i["code"],
        "reminder": (start - timedelta(minutes=30)).isoformat(),
    }
# [/book:29]
