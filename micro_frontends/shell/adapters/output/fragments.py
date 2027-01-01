from __future__ import annotations

import os

from common.web import http

TEAMS = {"schedule": os.environ.get("SCHEDULE", "http://schedule.ourcinema.internal"),
           "checkout": os.environ.get("CHECKOUT", "http://checkout.ourcinema.internal")}


# [book:7]
class HttpFragments:
    async def fetch(self, team: str, name: str, **parameters) -> str:
        response = await http.get(f"{TEAMS[team]}/fragments/{name}", params=parameters,
                                  timeout=0.3)
        return response.text
# [/book:7]
