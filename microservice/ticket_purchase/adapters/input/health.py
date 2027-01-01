from __future__ import annotations

from common.web import app, json, response

# [book:liveness_readiness]
shutting_down = False
# [/book:liveness_readiness]


def on_shut_down() -> None:
    global shutting_down
    shutting_down = True


def routes(database, redis):
    # [book:liveness_readiness]
    @app.get("/health/ready")
    async def ready(req):
        if shutting_down:
            return response(503)
        try:
            await database.execute("SELECT 1")
            await redis.ping()
        except Exception:
            return response(503)
        return json({"ready": True})

    @app.get("/health/live")
    async def live(req):
        return json({"live": True})
    # [/book:liveness_readiness]
