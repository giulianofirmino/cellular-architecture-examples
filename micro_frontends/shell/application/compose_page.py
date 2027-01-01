from __future__ import annotations

import asyncio
from typing import Protocol

UNAVAILABLE = "<p>Content unavailable at the moment.</p>"


class Fragments(Protocol):
    async def fetch(self, team: str, name: str, **parameters) -> str: ...


# [book:7]
class ComposeShowtimePage:
    # [omit]
    def __init__(self, fragments: Fragments, header: str = "<header>Our Cinema</header>"):
        self.fragments, self.header = fragments, header

    # [/omit]
    async def execute(self, showtime_id: str) -> str:
        movie, purchase = await asyncio.gather(
            self._or_notice("schedule", "movie", showtimeId=showtime_id),
            self._or_notice("checkout", "purchase", showtimeId=showtime_id))
        return f"<!doctype html><html><body>{self.header}{movie}{purchase}</body></html>"

    async def _or_notice(self, team, name, **parameters) -> str:
        try:
            return await self.fragments.fetch(team, name, **parameters)
        except Exception:
            return UNAVAILABLE
# [/book:7]
