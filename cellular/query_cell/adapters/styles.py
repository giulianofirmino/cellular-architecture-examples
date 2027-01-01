from __future__ import annotations

import os

from common.boxes import command
from common.channels import consume, publish
from common.web import app, http, json, response

from ..application.schedule import ComposeSchedule, ReadSchedule, Project

MOVIES = os.environ.get("MOVIES", "http://movie-management")
SOURCE = "movie-browsing"
WEBHOOK = os.environ.get("MOVIE_BROWSING", "https://movie-browsing.ourcinema.internal") + "/callbacks/responses"


class HttpMovieManagement:
    # [book:230]
    async def movie(self, movie_id):
        return (await http.get(f"{MOVIES}/movies/{movie_id}")).json()

    async def showtimes(self, movie_id):
        return (await http.get(f"{MOVIES}/showtimes", params={"movieId": movie_id})).json()
    # [/book:230]


def request_driven(compose: ComposeSchedule):
    # [book:230]
    @app.get("/schedule/{movieId}")
    async def schedule(req):
        return json(await compose.execute(req.params["movieId"]))
    # [/book:230]


def read_routes(read: ReadSchedule):
    # [book:231]
    @app.get("/schedule/{movieId}")
    async def schedule(req):
        return json(await read.execute(req.params["movieId"]))
    # [/book:231]


def projection_in_channel(project: Project):
    # [book:231]
    # [book:233]
    consume("movie-browsing.inbound", lambda e: project.execute(e["type"], e["data"]))
    # [/book:233]
    # [/book:231]


def result_composition():
    pending: dict[str, dict] = {}

    # [book:232]
    @app.post("/queries/schedule")
    async def on_request(req):
        request = req.json()
        pending[request["correlationid"]] = {"request": request, "parts": {}}
        for type in ("GetMovie", "GetShowtimes"):
            await publish("movie-browsing.outbound", command(type, request["data"], request["correlationid"],
                                                               SOURCE, WEBHOOK))
        return json({"correlationid": request["correlationid"]}, status=202)

    @app.post("/callbacks/responses")
    async def on_answer(req):
        r = req.json()
        p = pending.get(r["correlationid"])
        if p is not None:
            p["parts"][r["type"]] = r["data"]
            if len(p["parts"]) == 2:
                request = pending.pop(r["correlationid"])["request"]
                await http.post(request["replyto"], json={"kind": "result", "type": "ScheduleQueried",
                                "correlationid": request["correlationid"],
                                "data": {**p["parts"]["MovieQueried"], "showtimes": p["parts"]["ShowtimesQueried"]}})
        return response(204)
    # [/book:232]


def projection_signals(project: Project, signals):
    # [book:234]
    for type in ("MovieRegistered", "ShowtimeScheduled", "ShowtimeChanged", "ShowtimeCanceled"):
        signals.on(type, lambda e: project.execute(e.type, e.data))
    # [/book:234]
