import pandas as pd

try:
    from trino.auth import OAuth2Authentication
    from trino.dbapi import connect
except ImportError:
    from common.pending import pending
    OAuth2Authentication = connect = pending("trino", "pip install trino")

# [book:276]
trino = connect(host="trino.ourcinema.internal", port=443, http_scheme="https", auth=OAuth2Authentication())
query = (
    "SELECT v.showtime_id, v.tickets, v.revenue, o.occupancy_rate "
    "FROM sales_showtime.gold.sales_showtime v "
    "JOIN occupancy_rate.gold.showtime_occupancy_rate o ON o.showtime_id = v.showtime_id "
    "ORDER BY v.revenue DESC LIMIT 10")
sales = pd.read_sql(query, trino)
# [/book:276]
