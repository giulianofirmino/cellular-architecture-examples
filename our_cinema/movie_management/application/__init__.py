from __future__ import annotations

from datetime import datetime
from typing import Protocol

from our_cinema.common.model import Money
from our_cinema.common.ports import Events, Repository

from ..model import Movie, Screen, Showtime


class Movies(Repository[Movie], Protocol):
    async def now_showing(self) -> list[Movie]: ...


class Showtimes(Repository[Showtime], Protocol):
    async def movie(self, movie_id: str) -> list[Showtime]: ...


class Screens(Protocol):
    async def por_id(self, id: str) -> Screen | None: ...


class _Publishes:
    async def _write(self, repo, aggregate, events: Events, correlation=None):
        await repo.save(aggregate)
        for e in aggregate.withdraw_events():
            await events.publish(e, correlation)


class RegisterMovie(_Publishes):
    def __init__(self, movies: Movies, events: Events):
        self.movies, self.events = movies, events

    async def execute(self, title: str, synopsis: str, duration: int, rating: str) -> Movie:
        movie = Movie.register(title, synopsis, duration, rating)
        await self._write(self.movies, movie, self.events)
        return movie


class ChangeSynopsis(_Publishes):
    def __init__(self, movies: Movies, events: Events):
        self.movies, self.events = movies, events

    async def execute(self, movie_id: str, synopsis: str) -> Movie:
        movie = await self.movies.por_id(movie_id)
        movie.change_synopsis(synopsis)
        await self._write(self.movies, movie, self.events)
        return movie


class ScheduleShowtime(_Publishes):
    def __init__(self, movies: Movies, screens: Screens, showtimes: Showtimes, events: Events):
        self.movies, self.screens, self.showtimes, self.events = movies, screens, showtimes, events

    async def execute(self, movie_id: str, screen_id: str, start: datetime, price: int) -> Showtime:
        showtime = Showtime.schedule(await self.movies.por_id(movie_id), await self.screens.por_id(screen_id),
                                  start, Money(price))
        await self._write(self.showtimes, showtime, self.events)
        return showtime


class CancelShowtime(_Publishes):
    def __init__(self, showtimes: Showtimes, events: Events):
        self.showtimes, self.events = showtimes, events

    async def execute(self, showtime_id: str, reason: str) -> Showtime:
        showtime = await self.showtimes.por_id(showtime_id)
        showtime.cancel(reason)
        await self._write(self.showtimes, showtime, self.events)
        return showtime


class GetMovie:
    def __init__(self, movies: Movies):
        self.movies = movies

    async def execute(self, movie_id: str) -> Movie | None:
        return await self.movies.por_id(movie_id)


class GetShowtime:
    def __init__(self, showtimes: Showtimes, movies: Movies):
        self.showtimes, self.movies = showtimes, movies

    async def execute(self, showtime_id: str) -> tuple[Showtime, Movie] | None:
        showtime = await self.showtimes.por_id(showtime_id)
        if showtime is None:
            return None
        return showtime, await self.movies.por_id(showtime.movie_id)


class GetShowtimes:
    def __init__(self, showtimes: Showtimes):
        self.showtimes = showtimes

    async def execute(self, movie_id: str) -> list[Showtime]:
        return [s for s in await self.showtimes.movie(movie_id) if not s.canceled]
