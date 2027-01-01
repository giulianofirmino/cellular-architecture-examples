from __future__ import annotations

from common.pending import pending

movies = pending("movies", "MongoDB movies collection (motor)")


# [book:db_document]
async def showtimes_imax_today(start: str, end: str) -> list[dict]:
    return await movies.find(
        {"showtimes": {"$elemMatch": {"screen": "IMAX", "start": {"$gte": start, "$lt": end}}}},
        {"title": 1, "rating": 1, "showtimes.$": 1},
    ).to_list(50)


async def schedule_showtime(movie_id: str, showtime: dict) -> None:
    await movies.update_one({"_id": movie_id}, {"$push": {"showtimes": showtime}})
# [/book:db_document]
