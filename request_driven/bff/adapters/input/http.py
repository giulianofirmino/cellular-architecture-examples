from __future__ import annotations

from common.web import app, json

from ...application.queries import Buy, MoviesNowShowing, MyPurchases, DayReport, StartScreen


def routes(my: MyPurchases, report: DayReport, now_showing: MoviesNowShowing, start: StartScreen,
          buy: Buy):
    # [book:24]
    @app.get("/my-purchases")
    async def my_purchases(req):
        return json(await my.execute(req.customer_id))
    # [/book:24]

    @app.get("/reports/purchases")
    async def day_report(req):
        return json(await report.execute(req.cinema_id, req.query["data"]))

    @app.get("/now-showing")
    async def movies_now_showing(req):
        return json(await now_showing.execute(req.cinema_id))

    # [book:46]
    @app.get("/start")
    async def start_screen(req):
        return json(await start.execute(req.cinema_id, req.user_id))
    # [/book:46]

    @app.post("/purchases")
    async def create_purchase(req):
        return json(await buy.execute(req.json()), status=201)
