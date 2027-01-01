from __future__ import annotations

from common.kafka import consumer
from common.web import app, json

from ...application.follow import Follow, Buy, Project


def routes(buy: Buy, follow: Follow):
    # [book:new_bff_buy]
    @app.post("/purchases")
    async def create(req):
        return json(await buy.execute(req.json()), status=202)

    @app.get("/purchases/{id}")
    async def purchase(req):
        return json(await follow.execute(req.params["id"]))
    # [/book:new_bff_buy]


# [book:new_bff_projection]
async def projection(project: Project):
    async for msg in consumer("bff.inbound", group="site-bff"):
        await project.execute(msg.value)
# [/book:new_bff_projection]
