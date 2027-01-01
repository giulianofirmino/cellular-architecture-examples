from __future__ import annotations

import os
from datetime import datetime

from our_cinema.common.model import Money
from our_cinema.common.ports import VersionConflict
from our_cinema.movie_management.model import Movie, Showtime

try:
    from motor.motor_asyncio import AsyncIOMotorClient
except ImportError:
    AsyncIOMotorClient = None

DATABASE_URL = os.environ.get("DATABASE_URL", "mongodb://movie_management_app@db-movie-management:27017/movie_management")


def database():
    return AsyncIOMotorClient(DATABASE_URL).get_default_database()


class _Mongo:
    collection = ""

    def __init__(self, db):
        self.c = db[self.collection]

    async def save(self, aggregate) -> None:
        doc = self.for_document(aggregate)
        r = await self.c.replace_one({"_id": aggregate.id, "version": aggregate.version}, {**doc, "version": aggregate.version + 1},
                                     upsert=aggregate.version == 0)
        if r.matched_count == 0 and r.upserted_id is None:
            raise VersionConflict(aggregate.id)
        aggregate.version += 1


class MoviesMongo(_Mongo):
    collection = "movies"

    async def por_id(self, id):
        d = await self.c.find_one({"_id": id})
        return d and Movie(id=d["_id"], title=d["title"], synopsis=d["synopsis"], duration=d["duration"],
                           rating=d["rating"], version=d["version"])

    async def now_showing(self):
        return [await self.por_id(d["_id"]) async for d in self.c.find({}, {"_id": 1})]

    def for_document(self, f):
        return {"_id": f.id, "title": f.title, "synopsis": f.synopsis, "duration": f.duration,
                "rating": f.rating}


class ShowtimesMongo(_Mongo):
    collection = "showtimes"

    async def por_id(self, id):
        d = await self.c.find_one({"_id": id})
        return d and Showtime(id=d["_id"], movie_id=d["movieId"], screen=d["screen"], start=datetime.fromisoformat(d["start"]),
                            price=Money(d["price"]), canceled=d["canceled"], occupied=set(d["occupied"]),
                            version=d["version"])

    async def movie(self, movie_id):
        return [await self.por_id(d["_id"]) async for d in self.c.find({"movieId": movie_id}, {"_id": 1})]

    def for_document(self, s):
        return {"_id": s.id, "movieId": s.movie_id, "screen": s.screen, "start": s.start.isoformat(),
                "price": s.price.cents, "canceled": s.canceled, "occupied": sorted(s.occupied)}
