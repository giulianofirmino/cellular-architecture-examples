"""Uma base por agente: a Recomendação de Filmes indexa e consulta a sua própria cópia das sinopses."""
from __future__ import annotations

try:
    from langchain_openai import OpenAIEmbeddings
    from langchain_postgres import PGVector
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    from agentic._ausente import OpenAIEmbeddings, PGVector, RecursiveCharacterTextSplitter

from comum.canais import consumir


# [livro:ag_base_por_agente]
# o banco é do serviço do agente: ele escolhe a divisão em trechos e o modelo de embeddings
base = PGVector(embeddings=OpenAIEmbeddings(model="text-embedding-3-small"),
                collection_name="sinopses", connection="postgresql://recomendacao-db/recomendacao")
divisor = RecursiveCharacterTextSplitter(chunk_size=400, chunk_overlap=40)   # trechos curtos, para gosto


@consumir("gestao-filmes.outbound")                     # cada agente indexa a sua cópia, a partir do evento
async def indexar(evento):
    if evento["type"] in ("FilmeCadastrado", "SinopseAlterada"):
        f = evento["data"]
        await base.adelete(filter={"filme_id": f["filmeId"]})                 # a versão anterior sai
        trechos = divisor.split_text(f["sinopse"])
        await base.aadd_texts(trechos, metadatas=[{"filme_id": f["filmeId"]}] * len(trechos))


async def parecidos(descricao: str) -> list[str]:
    return [d.metadata["filme_id"] for d in await base.asimilarity_search(descricao, k=5)]
# [/livro:ag_base_por_agente]
