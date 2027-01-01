from __future__ import annotations

try:
    from langchain_openai import OpenAIEmbeddings
    from langchain_postgres import PGVector
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    from agentic._missing import OpenAIEmbeddings, PGVector, RecursiveCharacterTextSplitter

from common.channels import consume


# [book:ag_base_by_agent]
base = PGVector(embeddings=OpenAIEmbeddings(model="text-embedding-3-small"),
                collection_name="synopses", connection="postgresql://recommendation-db/recommendation")
divider = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=40)


@consume("movie-management.outbound")
async def index(event):
    if event["type"] in ("MovieRegistered", "SynopsisChanged"):
        f = event["data"]
        await base.adelete(filter={"movie_id": f["movieId"]})
        passages = divider.split_text(f["synopsis"])
        await base.aadd_texts(passages, metadatas=[{"movie_id": f["movieId"]}] * len(passages))


async def similar(description: str) -> list[str]:
    return [d.metadata["movie_id"] for d in await base.asimilarity_search(description, k=5)]
# [/book:ag_base_by_agent]
