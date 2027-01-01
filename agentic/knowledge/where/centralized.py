from __future__ import annotations

try:
    from langchain_openai import OpenAIEmbeddings
    from langchain_postgres import PGVector
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    from agentic._missing import OpenAIEmbeddings, PGVector, RecursiveCharacterTextSplitter

from common.channels import consume
from common.web import Request, app, json


# [book:ag_base_centralized]
base = PGVector(embeddings=OpenAIEmbeddings(model="text-embedding-3-small"),
                collection_name="knowledge", connection="postgresql://knowledge-db/knowledge")
divider = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=80)


async def index(event):
    if event["type"] in ("SynopsisChanged", "PolicyPublished"):
        d = event["data"]
        await base.adelete(filter={"origin": d["origin"]})
        passages = divider.split_text(d["text"])
        await base.aadd_texts(passages, metadatas=[{
            "origin": d["origin"], "collection": d["collection"], "profiles": d["profiles"]}] * len(passages))

consume("movie-management.outbound", index)
consume("service.outbound", index)


@app.post("/queries")
async def get(req: Request):
    p = req.json()
    docs = await base.asimilarity_search(p["question"], k=p.get("limit", 5), filter={
        "collection": {"$in": p["collections"]}, "profiles": {"$contains": p["profile"]}})
    return json({"passages": [{"origin": d.metadata["origin"], "text": d.page_content} for d in docs]})
# [/book:ag_base_centralized]
