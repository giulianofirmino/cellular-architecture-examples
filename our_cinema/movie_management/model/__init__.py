from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from our_cinema.common.model import Aggregate, Money, DomainEvent, BusinessRule, new_id

RATINGS = ("L", "10", "12", "14", "16", "18")


@dataclass(frozen=True)
class MovieRegistered(DomainEvent):
    movie_id: str
    title: str
    synopsis: str
    duration: int
    rating: str


@dataclass(frozen=True)
class SynopsisChanged(DomainEvent):
    movie_id: str
    synopsis: str


@dataclass(frozen=True)
class ShowtimeScheduled(DomainEvent):
    showtime_id: str
    movie_id: str
    screen: str
    start: datetime
    price: int


@dataclass(frozen=True)
class ShowtimeChanged(DomainEvent):
    showtime_id: str
    movie_id: str
    screen: str
    start: datetime
    price: int


@dataclass(frozen=True)
class ShowtimeCanceled(DomainEvent):
    showtime_id: str
    movie_id: str
    reason: str


class InvalidRating(BusinessRule):
    code = "INVALID_RATING"


class ShowtimeClosed(BusinessRule):
    code = "SHOWTIME_CLOSED"


@dataclass
class Movie(Aggregate):
    id: str
    title: str
    synopsis: str
    duration: int
    rating: str

    @staticmethod
    def register(title: str, synopsis: str, duration: int, rating: str) -> Movie:
        if rating not in RATINGS:
            raise InvalidRating(rating)
        movie = Movie(id=new_id(), title=title, synopsis=synopsis, duration=duration, rating=rating)
        movie.record(MovieRegistered(movie.id, title, synopsis, duration, rating))
        return movie

    def change_synopsis(self, synopsis: str) -> SynopsisChanged:
        self.synopsis = synopsis
        return self.record(SynopsisChanged(self.id, synopsis))


@dataclass(frozen=True)
class Screen:
    id: str
    capacity: int
    seats: tuple[str, ...]


@dataclass
class Showtime(Aggregate):
    id: str
    movie_id: str
    screen: str
    start: datetime
    price: Money
    canceled: bool = False
    occupied: set[str] = field(default_factory=set)

    @staticmethod
    def schedule(movie: Movie, screen: Screen, start: datetime, price: Money) -> Showtime:
        showtime = Showtime(id=new_id(), movie_id=movie.id, screen=screen.id, start=start, price=price)
        showtime.record(ShowtimeScheduled(showtime.id, movie.id, screen.id, start, price.cents))
        return showtime

    def change(self, start: datetime | None = None, price: Money | None = None) -> ShowtimeChanged:
        self._open()
        self.start, self.price = start or self.start, price or self.price
        return self.record(ShowtimeChanged(self.id, self.movie_id, self.screen, self.start, self.price.cents))

    def cancel(self, reason: str) -> ShowtimeCanceled:
        self._open()
        self.canceled = True
        return self.record(ShowtimeCanceled(self.id, self.movie_id, reason))

    def ends(self, movie: Movie) -> datetime:
        return self.start + timedelta(minutes=movie.duration)

    def _open(self) -> None:
        if self.canceled:
            raise ShowtimeClosed(self.id)
