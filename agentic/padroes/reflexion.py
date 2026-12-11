"""Padrão de reflexão: o agente tenta, avalia o próprio resultado e tenta de novo com a lição na memória."""
from __future__ import annotations

from pydantic import BaseModel
from agentic.modelos import MODELO_RACIOCINIO

try:
    from langchain.agents import create_agent
    from langchain.chat_models import init_chat_model
except ImportError:
    from agentic._ausente import create_agent, init_chat_model


# [livro:ag_reflexion]
class Avaliacao(BaseModel):
    aprovado: bool
    licao: str          # o que fazer diferente na próxima tentativa


agente = create_agent(MODELO_RACIOCINIO, tools=[])      # o agente que monta a promoção
avaliador = init_chat_model(MODELO_RACIOCINIO).with_structured_output(Avaliacao)


async def montar_promocao(pedido: str, tentativas: int = 3) -> str:
    licoes: list[str] = []                                # memória episódica das tentativas
    for _ in range(tentativas):
        r = await agente.ainvoke({"messages": [{"role": "user", "content":
            f"{pedido}\nLições das tentativas anteriores: {licoes}"}]})
        proposta = r["messages"][-1].content
        a = await avaliador.ainvoke(f"A promoção respeita a margem mínima e a política de preços? {proposta}")
        if a.aprovado:
            return proposta
        licoes.append(a.licao)                            # a crítica vira memória, e não um novo prompt fixo
    raise RuntimeError(f"sem proposta aprovada; lições: {licoes}")
# [/livro:ag_reflexion]
