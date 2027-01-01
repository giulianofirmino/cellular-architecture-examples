from __future__ import annotations

import json

# [book:ic_features]
FEATURES_24H = """
SELECT count(*)                       AS purchases_24h,
       coalesce(sum(seats), 0)     AS seats_24h,
       count(DISTINCT showtime_id)      AS distinct_showtimes_24h,
       count(*) FILTER (WHERE rejected) AS refusals_24h
  FROM purchases
 WHERE cpf = $1 AND created_at > now() - interval '24 hours'
"""

class FeaturesPostgres:
    def __init__(self, connection):
        self.db = connection

    async def de(self, cpf: str) -> dict:
        return dict(await self.db.fetchrow(FEATURES_24H, cpf))
# [/book:ic_features]


class PredictionsPostgres:
    def __init__(self, connection):
        self.db = connection

    async def record(self, cpf, version, features, score) -> None:
        await self.db.execute("INSERT INTO predictions (cpf, version, features, score) VALUES ($1, $2, $3, $4)",
                              cpf, version, json.dumps(features), score)

    async def scores(self, version: str, since: str, until: str) -> list[float]:
        lines = await self.db.fetch("SELECT score FROM predictions WHERE version = $1 AND moment >= $2 AND moment < $3",
                                     version, since, until)
        return [l["score"] for l in lines]
