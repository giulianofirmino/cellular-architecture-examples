from __future__ import annotations

import asyncio
import random
import time
from typing import Any, Awaitable, Callable


class CircuitBreaker:
    def __init__(self, call: Callable[[Any], Awaitable[Any]], volume_min=20, failure_limit=0.5,
                 reopen_after=30.0, fallback=None, on_open=None, on_close=None):
        self._call, self._fallback = call, fallback
        self._volume, self._limit, self._reopen = volume_min, failure_limit, reopen_after
        self._on_open, self._on_close = on_open or (lambda: None), on_close or (lambda: None)
        self._calls = self._failures = 0
        self._open_at: float | None = None

    async def call(self, request):
        if self._open_at is not None and time.monotonic() - self._open_at < self._reopen:
            return await self._appeal(request)
        try:
            result = await self._call(request)
        except Exception:
            self._record(failed=True)
            return await self._appeal(request)
        self._record(failed=False)
        return result

    async def _appeal(self, request):
        if self._fallback is None:
            raise RuntimeError("circuit open")
        r = self._fallback(request)
        return await r if asyncio.iscoroutine(r) else r

    def _record(self, failed: bool):
        if self._open_at is not None:
            if failed:
                self._open_at = time.monotonic()
            else:
                self._open_at, self._calls, self._failures = None, 0, 0
                self._on_close()
            return
        self._calls += 1
        self._failures += failed
        if self._calls >= self._volume and self._failures / self._calls >= self._limit:
            self._open_at = time.monotonic()
            self._on_open()


class DataLoader:
    def __init__(self, fetch_batch: Callable[[list], Awaitable[list]]):
        self._fetch, self._queue, self._scheduled = fetch_batch, [], False

    async def load(self, key):
        future = asyncio.get_running_loop().create_future()
        self._queue.append((key, future))
        if not self._scheduled:
            self._scheduled = True
            asyncio.get_running_loop().call_soon(lambda: asyncio.ensure_future(self._dispatch()))
        return await future

    async def _dispatch(self):
        queue, self._queue, self._scheduled = self._queue, [], False
        amounts = await self._fetch([c for c, _ in queue])
        for (_, future), amount in zip(queue, amounts):
            future.set_result(amount)


# [book:39]
TEMPORARY = {"UNAVAILABLE", "DEADLINE_EXCEEDED", "RESOURCE_EXHAUSTED"}


def temporary(error: Exception) -> bool:
    code = getattr(error, "code", None)
    code = code() if callable(code) else code
    return getattr(code, "name", code) in TEMPORARY or getattr(error, "status", None) in (502, 503, 504)


async def com_retry(call, attempts=3, base=0.2):
    for n in range(1, attempts + 1):
        try:
            return await call()
        except Exception as error:
            if not temporary(error) or n == attempts:
                raise
            await asyncio.sleep(base * 2 ** (n - 1) * (0.5 + random.random()))
# [/book:39]


class Overload(Exception):
    ...

# [book:45]
class Bulkhead:
    def __init__(self, limit: int, name: str):
        self.limit, self.name, self.in_use = limit, name, 0

    async def call(self, call):
        if self.in_use >= self.limit:
            raise Overload(f"{self.name} at the limit")
        self.in_use += 1
        try:
            return await call()
        finally:
            self.in_use -= 1
# [/book:45]


# [book:46]
async def with_deadline(call, seconds):
    return await asyncio.wait_for(call, seconds)


async def with_reservation(call, after):
    first = asyncio.ensure_future(call())
    done, _ = await asyncio.wait({first}, timeout=after)
    if done:
        return first.result()
    reservation = asyncio.ensure_future(call())
    done, pending = await asyncio.wait({first, reservation}, return_when=asyncio.FIRST_COMPLETED)
    for p in pending:
        p.cancel()
    return done.pop().result()
# [/book:46]
