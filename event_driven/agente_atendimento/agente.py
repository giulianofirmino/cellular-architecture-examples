"""Agente de atendimento em Event-Driven: pergunta por chamada, espera consumindo o tópico da Compra, resposta no outbound."""
from __future__ import annotations

import os

try:
    from langchain.agents import create_agent
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
except ImportError:                                       # pip install -r agentic/requirements.txt
    from agentic._ausente import AsyncPostgresSaver, create_agent

from agentic.mensageria import Execucao, acao_assincrona
from comum.canais import consumir, publicar
from comum.web import app, em_segundo_plano, http, resposta
from agentic.modelos import MODELO_RACIOCINIO

COMPRAS = os.environ.get("COMPRAS", "http://compra-ingressos")


# [livro:ed_conversa_agente]
TROCAR = acao_assincrona("TrocarSessao", "Troca a sessão de uma compra, depois de o cliente confirmar.",
                         {"type": "object", "required": ["compraId", "sessaoId", "assentos"],
                          "properties": {"compraId": {"type": "string"}, "sessaoId": {"type": "string"},
                                         "assentos": {"type": "array", "items": {"type": "string"}}}})

def montar(memoria: AsyncPostgresSaver) -> Execucao:
    agente = create_agent(model=MODELO_RACIOCINIO, tools=[TROCAR], checkpointer=memoria,
                          system_prompt="Você atende os clientes do Nosso Cinema e troca sessões quando pedido.")

    async def enviar(acao: str, entrada: dict, correlacao: str) -> None:
        # a Compra aceita a chamada, mas o resultado não volta nela: chega depois, como evento da Compra
        await http.post(f"{COMPRAS}/compras/{entrada['compraId']}/troca", json=entrada,
                        headers={"correlationid": correlacao, "Idempotency-Key": correlacao})
    return Execucao(agente, enviar)
# [/livro:ed_conversa_agente]


# [livro:ed_conversa_receber]
def receber(execucao: Execucao):
    async def responder(conversa: str, texto: str | None) -> None:
        if texto:                                          # o tópico de saída do agente leva só respostas
            await publicar("atendimento.outbound", {"kind": "answer", "type": "RespostaAtendimentoCliente",
                                                    "correlationid": conversa, "data": {"texto": texto}})

    @app.post("/conversas/perguntas")                      # a pergunta chega por uma chamada, aceita na hora
    async def perguntar(req):
        p = req.json()
        async def iniciar():
            await responder(p["conversaId"], await execucao.iniciar(p["conversaId"], p["texto"]))
        em_segundo_plano(iniciar())
        return resposta(202)

    @consumir("compra-ingressos.outbound")                          # o agente consome o tópico de saída da Compra
    async def ao_receber(e):
        if await execucao.espera(e["correlationid"]):      # só os eventos das chamadas deste agente
            conversa = e["correlationid"].rpartition(":")[0]
            await responder(conversa, await execucao.retomar(e["correlationid"], {"tipo": e["type"], **e["data"]}))
# [/livro:ed_conversa_receber]
