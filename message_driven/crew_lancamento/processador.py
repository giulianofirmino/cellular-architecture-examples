"""A equipe de lançamento do CrewAI como processador de mensagens: recebe a pergunta e publica a resposta, sem publicar eventos."""
from __future__ import annotations

from agentic.multi.crew import lancamento
from comum.canais import consumir, publicar


# [livro:md_crew]
@consumir("lancamento.inbound")                            # a tarefa chega como pergunta, e espera na fila
async def preparar(msg):
    if msg["type"] != "PerguntaPlanoLancamento":
        return
    resultado = await lancamento.akickoff(inputs={"filme": msg["data"]["filme"]})   # sem bloquear o consumidor
    # o agente não muda estado de domínio: devolve uma resposta, e não um evento
    await publicar("lancamento.outbound", {"kind": "answer", "type": "RespostaPlanoLancamento",
                                           "correlationid": msg["correlationid"], "inreplyto": msg["id"],
                                           "data": {"filme": msg["data"]["filme"], "resposta": resultado.raw}})
# [/livro:md_crew]
