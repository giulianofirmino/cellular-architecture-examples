"""Agente de atendimento em Message-Driven com LangChain: as ações saem pelo canal de saída do agente."""
from __future__ import annotations

try:
    from langchain.agents import create_agent
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
except ImportError:                                       # pip install -r agentic/requirements.txt
    from agentic._ausente import AsyncPostgresSaver, create_agent

from agentic.mensageria import Execucao, acao_assincrona
from comum.canais import consumir, publicar
from agentic.modelos import MODELO_RACIOCINIO


# [livro:md_agente]
TROCAR = acao_assincrona("TrocarSessao", "Troca a sessão de uma compra, depois de o cliente confirmar.",
                         {"type": "object", "required": ["compraId", "sessaoId", "assentos"],
                          "properties": {"compraId": {"type": "string"}, "sessaoId": {"type": "string"},
                                         "assentos": {"type": "array", "items": {"type": "string"}}}})

def montar(memoria: AsyncPostgresSaver) -> Execucao:
    agente = create_agent(model=MODELO_RACIOCINIO, tools=[TROCAR], checkpointer=memoria,
                          system_prompt="Você atende os clientes do Nosso Cinema e troca sessões quando pedido.")

    async def enviar(acao: str, entrada: dict, correlacao: str) -> None:   # sem destino: o agente não sabe quem executa
        await publicar("atendimento.outbound", {"kind": "command", "type": acao,
                                                "correlationid": correlacao, "data": entrada})
    return Execucao(agente, enviar)


def receber(execucao: Execucao):
    @consumir("atendimento.inbound")                       # perguntas do cliente e resultados das ações
    async def ao_receber(msg):
        if msg["kind"] == "question":                      # com o agente, a arquitetura ganha a pergunta
            conversa = msg["data"]["conversaId"]
            texto = await execucao.iniciar(conversa, msg["data"]["texto"])
        else:
            conversa = msg["correlationid"].rsplit(":", 1)[0]
            texto = await execucao.retomar(msg["correlationid"], {"tipo": msg["type"], **msg["data"]})
        if texto:
            await publicar("atendimento.outbound", {"kind": "answer", "type": "RespostaAtendimentoCliente",
                                                    "correlationid": conversa, "data": {"texto": texto}})
# [/livro:md_agente]
