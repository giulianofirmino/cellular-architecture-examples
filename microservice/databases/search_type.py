from __future__ import annotations

from common.pending import pending

search = pending("search", "async OpenSearch client")


# [book:db_search]
async def fetch_movies(text: str) -> list[dict]:
    r = await search.search(index="movies", body={
        "query": {"multi_match": {
            "query": text,
            "fields": ["title^3", "cast^2", "synopsis"],
            "fuzziness": "AUTO"}},
        "highlight": {"fields": {"synopsis": {}}}})
    return [{"movie": h["_id"], "relevance": h["_score"], **h["_source"]} for h in r["hits"]["hits"]]
# [/book:db_search]
