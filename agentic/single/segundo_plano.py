"""Agente em segundo plano: cada sessão cancelada aciona o agente de trocas para cada compra afetada."""
from __future__ import annotations

from comum.canais import consumir, publicar

from .tarefas import agente


# [livro:ag_segundo_plano]
@consumir("gestao-filmes.outbound")
async def ao_cancelar_sessao(evento):
    if evento["type"] != "SessaoCancelada":
        return
    for compra_id in evento["data"]["compras"]:
        # o thread_id é a compra: a reentrega do evento retoma a mesma conversa, em vez de começar outra
        config = {"configurable": {"thread_id": f"cancelamento-{compra_id}"}, "recursion_limit": 12}
        r = await agente.ainvoke({"messages": [{"role": "user", "content":
                f"A sessão da compra {compra_id} foi cancelada. Proponha ao cliente a melhor troca."}]},
                config=config, version="v2")
        if r.interrupts:                                      # ninguém está esperando: a aprovação vira uma pergunta na fila
            await publicar("atendimento.aprovacoes", {"kind": "question", "type": "PerguntaAprovacaoTroca",
                                                      "data": {"compraId": compra_id,
                                                               "acoes": r.interrupts[0].value["action_requests"]}})
# [/livro:ag_segundo_plano]
