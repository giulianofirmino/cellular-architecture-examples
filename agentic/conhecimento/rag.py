"""RAG fixo sobre o serviço de conhecimento: recuperar os trechos, depois responder só a partir deles."""
from __future__ import annotations

try:
    from langchain.chat_models import init_chat_model
except ImportError:
    from agentic._ausente import init_chat_model

from comum.web import http
from agentic.modelos import MODELO_RAPIDO

CONHECIMENTO = "http://conhecimento.nosso-cinema"


# [livro:ag_rag_uso]
modelo = init_chat_model(MODELO_RAPIDO)

INSTRUCOES = ("Responda à pergunta do cliente do Nosso Cinema apenas a partir dos trechos e cite a origem de "
              "cada informação entre colchetes. Se a resposta não estiver nos trechos, diga que não sabe.")


async def recuperar(pergunta: str, perfil: str) -> list[dict]:
    """O serviço de conhecimento gera o vetor, busca e filtra pelas permissões do perfil."""
    r = await http.post(f"{CONHECIMENTO}/consultas", json={
        "pergunta": pergunta, "colecoes": ["sinopses", "politicas"], "perfil": perfil, "limite": 5})
    return r.json()["trechos"]                                     # [{"origem": ..., "texto": ...}]


async def responder(pergunta: str, perfil: str = "cliente") -> str:
    trechos = await recuperar(pergunta, perfil)                    # a recuperação acontece sempre, antes
    if not trechos:
        return "Não encontrei essa informação. Posso chamar alguém do atendimento?"
    contexto = "\n\n".join(f"[{t['origem']}] {t['texto']}" for t in trechos)
    r = await modelo.ainvoke([{"role": "system", "content": INSTRUCOES},
                              {"role": "user", "content": f"Trechos:\n{contexto}\n\nPergunta: {pergunta}"}])
    return r.content
# [/livro:ag_rag_uso]
