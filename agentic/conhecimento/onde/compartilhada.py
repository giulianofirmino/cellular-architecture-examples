"""Base compartilhada: o Atendimento e a Recomendação leem e gravam no mesmo banco vetorial."""
from __future__ import annotations

try:
    from langchain_openai import OpenAIEmbeddings
    from langchain_postgres import PGVector
except ImportError:
    from agentic._ausente import OpenAIEmbeddings, PGVector


# [livro:ag_base_compartilhada]
# os dois agentes abrem o mesmo banco: o modelo de embeddings e a coleção amarram um ao outro
BANCO = "postgresql://conhecimento-db/conhecimento"
EMBEDDINGS = OpenAIEmbeddings(model="text-embedding-3-small")      # trocar exige reindexar e mudar os dois

# no agente de atendimento
politicas = PGVector(embeddings=EMBEDDINGS, collection_name="documentos", connection=BANCO)

async def buscar_politica(pergunta: str, perfil: str) -> list[str]:
    docs = await politicas.asimilarity_search(pergunta, k=4, filter={"tipo": "politica"})
    return [d.page_content for d in docs if perfil in d.metadata["perfis"]]   # o filtro fica a cargo do agente

# no agente de recomendação, outra equipe, o mesmo banco e a mesma coleção
sinopses = PGVector(embeddings=EMBEDDINGS, collection_name="documentos", connection=BANCO)

async def indexar_sinopse(filme_id: str, texto: str) -> None:
    await sinopses.aadd_texts([texto], metadatas=[{"tipo": "sinopse", "filme_id": filme_id}])
# [/livro:ag_base_compartilhada]
