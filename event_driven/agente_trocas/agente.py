"""Agente de trocas: um agente em segundo plano, acionado pelo evento de sessão cancelada."""
from __future__ import annotations

import json

from pydantic import BaseModel

try:
    from langchain.agents import create_agent
    from langchain.tools import tool
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
except ImportError:                                       # pip install -r agentic/requirements.txt
    from agentic._ausente import AsyncPostgresSaver, create_agent, tool

from comum.canais import consumir, publicar
from comum.web import http
from agentic.modelos import MODELO_RACIOCINIO

CINEMA = "http://gateway.nosso-cinema"


# [livro:ed_agente]
@tool
async def proximas_sessoes(filme_id: str, a_partir_de: str) -> list[dict]:
    """Lista as próximas sessões de um filme, com cinema, sala, formato e assentos livres."""
    return (await http.get(f"{CINEMA}/filmes/{filme_id}/sessoes", params={"aPartirDe": a_partir_de})).json()

@tool
async def preferencias_do_cliente(cliente_id: str) -> dict:
    """Consulta os cinemas, os horários e os formatos que o cliente costuma escolher."""
    return (await http.get(f"{CINEMA}/clientes/{cliente_id}/preferencias")).json()


class PropostaTroca(BaseModel):
    sessao_id: str
    mensagem: str


def montar(memoria: AsyncPostgresSaver):
    return create_agent(
        model=MODELO_RACIOCINIO, tools=[proximas_sessoes, preferencias_do_cliente],
        response_format=PropostaTroca,                    # a saída tem schema, e não é texto livre
        checkpointer=memoria,                             # cada execução fica guardada pelo thread_id
        system_prompt="Uma sessão foi cancelada. Escolha, entre as próximas sessões do mesmo filme, a que "
                      "melhor atende o cliente, e escreva uma mensagem curta oferecendo a troca.")
# [/livro:ed_agente]


# [livro:ed_agente_reagir]
def receber(agente):
    @consumir("gestao-filmes.outbound")                      # o agente reage, ninguém o chama
    async def ao_receber(evento):
        if evento["type"] != "SessaoCancelada":
            return
        d = evento["data"]
        for compra in d["compras"]:
            # a execução é identificada pelo evento e pela compra: numa reentrega, a proposta já guardada
            # no checkpointer é reaproveitada, em vez de o agente raciocinar e propor de novo
            config = {"configurable": {"thread_id": f'{evento["id"]}:{compra["compraId"]}'}}
            estado = await agente.aget_state(config)
            if "structured_response" not in estado.values:
                await agente.ainvoke({"messages": [{"role": "user", "content": json.dumps(
                    {"filmeId": d["filmeId"], "inicio": d["inicio"], "clienteId": compra["clienteId"]})}]},
                    config=config)
                estado = await agente.aget_state(config)
            proposta = estado.values["structured_response"]
            # o agente não muda estado e por isso não publica eventos: a proposta é uma resposta assíncrona,
            # no tópico de saída do agente, que a Notificação consome; a troca só acontece se o cliente aceitar
            await publicar("trocas.outbound", {
                "kind": "answer", "type": "PropostaTrocaSessao", "id": config["configurable"]["thread_id"],
                "correlationid": compra["compraId"],
                "data": {"clienteId": compra["clienteId"], "compraId": compra["compraId"],
                         "sessaoId": proposta.sessao_id, "texto": proposta.mensagem}},
                chave=compra["compraId"])
# [/livro:ed_agente_reagir]
