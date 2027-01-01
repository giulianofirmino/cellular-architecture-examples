from __future__ import annotations

from common.web import app, html
from micro_frontends.shell.application.compose_page import ComposeShowtimePage


def routes(compose: ComposeShowtimePage):
    # [book:7]
    @app.get("/showtimes/{id}")
    async def showtime(req):
        return html(await compose.execute(req.params["id"]))
    # [/book:7]
