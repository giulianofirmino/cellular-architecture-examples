from __future__ import annotations

try:
    from langchain_openai import OpenAIEmbeddings
    from langchain_postgres import PGVector
except ImportError:
    from agentic._missing import OpenAIEmbeddings, PGVector


# [book:ag_base_shared]
DATABASE = "postgresql://knowledge-db/knowledge"
EMBEDDINGS = OpenAIEmbeddings(model="text-embedding-3-small")

policies = PGVector(embeddings=EMBEDDINGS, collection_name="documents", connection=DATABASE)

async def fetch_policy(question: str, profile: str) -> list[str]:
    docs = await policies.asimilarity_search(question, k=4, filter={"type": "policy"})
    return [d.page_content for d in docs if profile in d.metadata["profiles"]]

synopses = PGVector(embeddings=EMBEDDINGS, collection_name="documents", connection=DATABASE)

async def index_synopsis(movie_id: str, text: str) -> None:
    await synopses.aadd_texts([text], metadatas=[{"type": "synopsis", "movie_id": movie_id}])
# [/book:ag_base_shared]
