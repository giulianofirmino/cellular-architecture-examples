"""LangChain em Signal-Driven: as ações descobertas na plataforma viram ferramentas que pausam o agente."""
from __future__ import annotations

try:
    from langchain.agents import create_agent
except ImportError:                                       # pip install -r agentic/requirements.txt
    from agentic._ausente import create_agent

from agentic.mensageria import Execucao, acao_assincrona
from signals import Signal, SignalClient
from agentic.modelos import MODELO_RACIOCINIO


# [livro:sd_langchain]
def montar(signals: SignalClient, memoria) -> Execucao:
    """As ações de signals.actions viram ferramentas; chamar uma delas é emitir o comando e pausar."""
    acoes = {a["name"]: a for a in signals.actions}
    ferramentas = [acao_assincrona(a["name"], a["description"], a["input_schema"]) for a in acoes.values()]
    agente = create_agent(model=MODELO_RACIOCINIO, tools=ferramentas, checkpointer=memoria,
                          system_prompt="Você atende os clientes do Nosso Cinema, em português e com poucas frases.")

    async def enviar(acao: str, entrada: dict, correlacao: str) -> None:
        await signals.emit(Signal.command(acao, correlationid=correlacao, data=entrada))   # sem destino

    execucao = Execucao(agente, enviar)

    async def retomar(s: Signal) -> None:                  # o evento, o resultado ou o erro da ação
        conversa = s.correlationid.rsplit(":", 1)[0]
        if texto := await execucao.retomar(s.correlationid, {"tipo": s.type, "natureza": s.kind, **s.data}):
            await signals.emit(Signal.answer("RespostaAtendimentoCliente", correlationid=conversa,
                                             data={"texto": texto}))

    for produzido in {p for a in acoes.values() for p in a["produces"]}:
        signals.on(produzido, retomar)
    return execucao
# [/livro:sd_langchain]


# [livro:sd_langchain_receber]
def receber(signals: SignalClient, execucao: Execucao) -> None:
    async def perguntar(p: Signal) -> None:                # a pergunta do cliente, da Presentation Cell
        if texto := await execucao.iniciar(p.correlationid, p.get("texto")):
            await signals.emit(Signal.answer("RespostaAtendimentoCliente", correlationid=p.correlationid,
                                             data={"texto": texto}))
    signals.on("PerguntaAtendimentoCliente", perguntar)
    signals.start()
# [/livro:sd_langchain_receber]
