"""A2A Server em Signal-Driven: uma célula que emite a pergunta e recebe a resposta do agente como sinais."""
from __future__ import annotations

from agentic.protocolos.a2a_servidor import A2AServer
from signals import Cell, Signal, SignalClient


# [livro:sd_a2a_server]
A2A_PUBLICO = (Cell.named("a2a-publico")
                   .emits("PerguntaAtendimentoCliente")                 # a pergunta de quem está fora
                   .interested_in("RespostaAtendimentoCliente"))        # e a resposta do agente


async def conectar() -> A2AServer:
    signals = await SignalClient.connect(A2A_PUBLICO)

    async def encaminhar(tarefa: dict, m: dict) -> None:
        texto = " ".join(p["text"] for p in m["parts"] if p["kind"] == "text")
        await signals.emit(Signal.question("PerguntaAtendimentoCliente", correlationid=tarefa["contextId"],
                                           data={"texto": texto}))

    servidor = A2AServer(encaminhar)

    async def responder(s: Signal) -> None:                  # a resposta, uma pergunta de volta ou um erro
        await servidor.ao_responder({"id": s.id, "kind": s.kind, "correlationid": s.correlationid, "data": s.data})
    signals.on("RespostaAtendimentoCliente", responder)
    signals.start()
    servidor.publicar()
    return servidor
# [/livro:sd_a2a_server]
