from __future__ import annotations


# [book:24]
def my_purchases(purchases: list[dict], payments: list[dict], tickets: list[dict]) -> list[dict]:
    return [{
        **c,
        "payment": next((p for p in payments if p["purchaseId"] == c["id"]), None),
        "tickets": [i for i in tickets if i["purchaseId"] == c["id"]],
    } for c in purchases]
# [/book:24]


def start_screen(movies, showtimes, tickets, combos, recommendations, banners) -> dict:
    amount = lambda r: None if isinstance(r, BaseException) else r      # noqa: E731
    return {"movies": movies, "showtimes": showtimes, "tickets": amount(tickets), "combos": amount(combos),
            "recommendations": amount(recommendations), "banners": amount(banners)}
