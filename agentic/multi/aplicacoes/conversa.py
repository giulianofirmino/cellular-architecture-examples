"""Conversa entre agentes de aplicações diferentes: a programação propõe, a operação aponta restrições."""
from __future__ import annotations

try:
    from langchain.agents import create_agent
    from langgraph.checkpoint.memory import InMemorySaver
except ImportError:
    from agentic._ausente import InMemorySaver, create_agent

from comum.web import http
from agentic.modelos import MODELO_RACIOCINIO

OPERACAO = "http://agente-operacao.nosso-cinema"


# [livro:ag_multiapp_conversa]
# na aplicação da programação; a operação é outra aplicação, com o mesmo endpoint de mensagens
programador = create_agent(MODELO_RACIOCINIO, tools=[], checkpointer=InMemorySaver(),   # filmes e salas
                           system_prompt="Você propõe a programação da semana do Nosso Cinema e a ajusta "
                                         "a cada restrição que a operação apontar.")


async def propor(texto: str, conversa: str) -> str:
    r = await programador.ainvoke({"messages": [{"role": "user", "content": texto}]},
                                  config={"configurable": {"thread_id": conversa}})
    return r["messages"][-1].content


async def montar_grade(semana: str, rodadas: int = 6) -> str:
    conversa = f"grade:{semana}"                                   # o mesmo id nas duas aplicações
    proposta = await propor(f"Monte a programação da semana de {semana}.", conversa)
    for _ in range(rodadas):                                       # o limite de rodadas encerra a conversa
        r = await http.post(f"{OPERACAO}/agente/mensagens", json={"conversa_id": conversa, "texto": proposta})
        resposta = r.json()["texto"]
        if "APROVADA" in resposta:
            return proposta
        proposta = await propor(f"A operação respondeu: {resposta}", conversa)
    raise RuntimeError(f"sem acordo em {rodadas} rodadas; a grade vai para uma pessoa")
# [/livro:ag_multiapp_conversa]
