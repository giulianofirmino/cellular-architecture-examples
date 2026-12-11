"""Serviço centralizado: o serviço de conhecimento é dono da base, indexa e responde às consultas."""
from __future__ import annotations

try:
    from langchain_openai import OpenAIEmbeddings
    from langchain_postgres import PGVector
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    from agentic._ausente import OpenAIEmbeddings, PGVector, RecursiveCharacterTextSplitter

from comum.canais import consumir
from comum.web import Requisicao, app, json


# [livro:ag_base_centralizada]
base = PGVector(embeddings=OpenAIEmbeddings(model="text-embedding-3-small"),
                collection_name="conhecimento", connection="postgresql://conhecimento-db/conhecimento")
divisor = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=80)


async def indexar(evento):                                      # os donos dos documentos avisam quando mudam
    if evento["type"] in ("SinopseAlterada", "PoliticaPublicada"):
        d = evento["data"]
        await base.adelete(filter={"origem": d["origem"]})
        trechos = divisor.split_text(d["texto"])
        await base.aadd_texts(trechos, metadatas=[{
            "origem": d["origem"], "colecao": d["colecao"], "perfis": d["perfis"]}] * len(trechos))

consumir("gestao-filmes.outbound", indexar)
consumir("atendimento.outbound", indexar)


@app.post("/consultas")                                         # o único contrato que os agentes conhecem
async def consultar(req: Requisicao):
    p = req.json()
    docs = await base.asimilarity_search(p["pergunta"], k=p.get("limite", 5), filter={
        "colecao": {"$in": p["colecoes"]}, "perfis": {"$contains": p["perfil"]}})   # permissão na consulta
    return json({"trechos": [{"origem": d.metadata["origem"], "texto": d.page_content} for d in docs]})
# [/livro:ag_base_centralizada]
