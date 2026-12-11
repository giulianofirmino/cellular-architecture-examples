"""Agente de atendimento em Command-Driven com LangChain: a ferramenta envia um comando e o agente pausa."""
from __future__ import annotations

from dataclasses import dataclass

try:
    from langchain.agents import create_agent
    from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
except ImportError:                                       # pip install -r agentic/requirements.txt
    from agentic._ausente import AsyncPostgresSaver, create_agent

from agentic.mensageria import Execucao, acao_assincrona
from comum.caixas import comando
from comum.canais import consumir
from nosso_cinema.comum.modelo import EventoDeDominio
from agentic.modelos import MODELO_RACIOCINIO

SOURCE = "atendimento-cliente"


@dataclass(frozen=True)
class RespostaAtendimentoCliente(EventoDeDominio):
    kind = "answer"                                       # com o agente, a arquitetura ganha a resposta
    conversa_id: str
    texto: str


# [livro:cd_agente]
TROCAR = acao_assincrona("TrocarSessao", "Troca a sessão de uma compra, depois de o cliente confirmar.",
                         {"type": "object", "required": ["compraId", "sessaoId", "assentos"],
                          "properties": {"compraId": {"type": "string"}, "sessaoId": {"type": "string"},
                                         "assentos": {"type": "array", "items": {"type": "string"}}}})
DESTINOS = {"TrocarSessao": "compra-ingressos"}           # quem executa cada comando: a caixa de entrada
RESPOSTAS = "atendimento.inbound"                         # os eventos dos seus comandos voltam à caixa do agente

def montar(caixas, memoria: AsyncPostgresSaver) -> Execucao:
    agente = create_agent(model=MODELO_RACIOCINIO, tools=[TROCAR], checkpointer=memoria,
                          system_prompt="Você atende os clientes do Nosso Cinema e troca sessões quando pedido.")

    async def enviar(acao: str, entrada: dict, correlacao: str) -> None:
        await caixas.enviar(f"{DESTINOS[acao]}.inbound", comando(acao, entrada, correlacao, SOURCE, RESPOSTAS))

    return Execucao(agente, enviar)
# [/livro:cd_agente]


# [livro:cd_agente_caixa]
def receber(execucao: Execucao, respostas, remetentes):    # respostas: RespostasAoRemetente
    @consumir("atendimento.inbound")
    async def receber_mensagem(msg):                       # perguntas e eventos chegam pela mesma caixa
        await (resultado(msg) if msg["kind"] in ("event", "result", "error") else pergunta(msg))

    async def pergunta(msg):                               # a pergunta do cliente, enviada pelo BFF
        remetentes.guardar(msg)                            # o replyto da pergunta: o webhook do BFF
        conversa = msg["data"]["conversaId"]
        await responder(conversa, await execucao.iniciar(conversa, msg["data"]["texto"]), msg["correlationid"])

    async def resultado(msg):                              # o evento de um comando do próprio agente
        conversa = msg["correlationid"].rsplit(":", 1)[0]
        texto = await execucao.retomar(msg["correlationid"], {"tipo": msg["type"], **msg["data"]})
        await responder(conversa, texto, conversa)

    async def responder(conversa, texto, correlacao):
        if texto:                                          # a resposta vai só para quem perguntou
            await respostas.publicar(RespostaAtendimentoCliente(conversa, texto), correlacao)
# [/livro:cd_agente_caixa]
