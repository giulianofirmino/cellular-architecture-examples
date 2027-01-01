from __future__ import annotations

from common.web import app, response

# [book:query_validate]
FILTERS = {"movie_id": int, "data": str, "screen": int}
FIELDS = {"id", "start", "screen", "price", "language"}
ORDERS = {"start", "price"}
DEFAULT_LIMIT, MAX_LIMIT = 20, 100


def validate(filters: dict, fields: list[str], order: str | None, limit) -> dict | None:
    if set(filters) - FILTERS.keys() or set(fields) - FIELDS:
        return None
    if order and order.lstrip("-") not in ORDERS:
        return None
    try:
        filters = {name: FILTERS[name](amount) for name, amount in filters.items()}
        limit = min(int(limit or DEFAULT_LIMIT), MAX_LIMIT)
    except (TypeError, ValueError):
        return None
    return {"filters": filters, "fields": fields or sorted(FIELDS), "order": order or "start", "limit": limit}


def para_sql(query: dict) -> tuple[str, dict]:
    where = " AND ".join(f"{name} = %({name})s" for name in query["filters"]) or "TRUE"
    order = query["order"].lstrip("-") + (" DESC" if query["order"].startswith("-") else "")
    sql = (f"SELECT {', '.join(query['fields'])} FROM showtimes WHERE {where} "
           f"ORDER BY {order} LIMIT {query['limit']}")
    return sql, query["filters"]
# [/book:query_validate]


def routes(database):
    async def answer(query: dict | None, invalid: int):
        if query is None:
            return response(invalid)
        sql, parameters = para_sql(query)
        return response(200, await database.fetch(sql, parameters),
                        {"Content-Type": "application/json", "Cache-Control": "public, max-age=60",
                         "Accept-Query": "application/json"})

    # [book:query_url]
    @app.get("/v1/showtimes")
    async def get_by_url(req):
        control = {"fields", "order", "limit"}
        filters = {name: amount for name, amount in req.query.items() if name not in control}
        fields = [c for c in req.query.get("fields", "").split(",") if c]
        return await answer(validate(filters, fields, req.query.get("order"), req.query.get("limit")), 400)
    # [/book:query_url]

    # [book:body_query]
    @app.query("/v1/showtimes")
    async def get_by_body(req):
        if req.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return response(415, headers={"Accept": "application/json"})
        body = req.json() or {}
        query = validate(body.get("filters", {}), body.get("fields", []), body.get("order"), body.get("limit"))
        return await answer(query, 422)

    app.post("/v1/showtimes/queries")(get_by_body)
    # [/book:body_query]
