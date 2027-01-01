class SalesDashboard:
    def __init__(self, trino):
        self.trino = trino

    # [book:277]
    async def sales(self):
        return await self.trino.get(
            "SELECT showtime_id, tickets, revenue FROM sales_showtime.gold.sales_showtime")
    # [/book:277]


def train_demand_forecast(pd, trino, model, features):
    # [book:278]
    history = pd.read_sql("SELECT showtime_id, tickets FROM sales_showtime.gold.sales_showtime", trino)
    model.fit(features(history), history["tickets"])
    # [/book:278]
