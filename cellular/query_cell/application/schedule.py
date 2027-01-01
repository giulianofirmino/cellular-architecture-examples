from __future__ import annotations

import asyncio
from typing import Protocol


class MovieManagement(Protocol):
    async def movie(self, movie_id: str) -> dict: ...
    async def showtimes(self, movie_id: str) -> list[dict]: ...


class Read(Protocol):
    async def schedule(self, movie_id: str) -> dict: ...
    async def apply(self, type: str, payload: dict) -> None: ...


class ComposeSchedule:
    def __init__(self, movies: MovieManagement):
        self.movies = movies

    # [book:230]
    async def execute(self, movie_id: str) -> dict:
        movie, showtimes = await asyncio.gather(self.movies.movie(movie_id), self.movies.showtimes(movie_id))
        return {**movie, "showtimes": showtimes}
    # [/book:230]


class ReadSchedule:
    def __init__(self, read: Read):
        self.read = read

    async def execute(self, movie_id: str) -> dict:
        return await self.read.schedule(movie_id)


class Project:
    def __init__(self, read: Read):
        self.read = read

    async def execute(self, type: str, payload: dict) -> None:
        await self.read.apply(type, payload)
