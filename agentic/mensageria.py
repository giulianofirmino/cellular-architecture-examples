"""LangChain e LangGraph em arquiteturas assíncronas: a ferramenta pausa o agente, e a resposta o retoma.

Nos frameworks, uma ferramenta é uma função que devolve o resultado na hora. Em Command-Driven, Message-Driven
e Signal-Driven, o resultado de uma ação chega depois, como uma mensagem. A adaptação usa o interrupt do
LangGraph: a ferramenta pausa o agente, o checkpointer guarda o estado, a mensagem é enviada, e o agente é
retomado quando o resultado chega, mesmo que em outra réplica.
"""
from __future__ import annotations

from typing import Awaitable, Callable

try:
    from langchain_core.tools import StructuredTool
    from langgraph.types import Command, interrupt
except ImportError:                                       # pip install -r agentic/requirements.txt
    from agentic._ausente import Command, StructuredTool, interrupt

Enviar = Callable[[str, dict, str], Awaitable[None]]       # (ação, entrada, correlationId)


# [livro:ag_msg_acao]
def acao_assincrona(nome: str, descricao: str, schema: dict) -> StructuredTool:
    """Uma ferramenta que não executa nada: pausa o agente pedindo que a ação seja enviada."""
    def pedir(**entrada) -> dict:
        return interrupt({"acao": nome, "entrada": entrada})   # na retomada, devolve o resultado recebido
    return StructuredTool.from_function(func=pedir, name=nome, description=descricao, args_schema=schema)
# [/livro:ag_msg_acao]


# [livro:ag_msg_execucao]
class Execucao:
    """Inicia e retoma o agente a partir de mensagens; o estado fica no checkpointer, e não na memória."""

    def __init__(self, agente, enviar: Enviar):
        self.agente, self.enviar = agente, enviar

    async def iniciar(self, conversa: str, mensagem: str) -> str | None:
        return await self._seguir(conversa, {"messages": [{"role": "user", "content": mensagem}]})

    async def retomar(self, correlacao: str, resultado: dict) -> str | None:
        conversa, pausa = correlacao.rsplit(":", 1)        # a conversa e a pausa que o resultado responde
        return await self._seguir(conversa, Command(resume={pausa: resultado}))

    async def espera(self, correlacao: str) -> bool:
        """Se a mensagem responde a uma pausa deste agente: o consumidor descarta o que não é dele."""
        conversa, _, pausa = correlacao.rpartition(":")
        if not conversa:
            return False
        estado = await self.agente.aget_state({"configurable": {"thread_id": conversa}})
        return any(i.id == pausa for i in estado.interrupts)

    async def _seguir(self, conversa: str, entrada) -> str | None:
        config = {"configurable": {"thread_id": conversa}, "recursion_limit": 12}
        r = await self.agente.ainvoke(entrada, config=config)
        pausas = r.get("__interrupt__", [])
        # o estado já foi salvo: só agora a mensagem sai. Uma pausa ainda sem resultado reaparece na próxima
        # retomada, com o mesmo id, e o reenvio leva a mesma correlação, que o receptor trata como repetida
        for p in pausas:
            await self.enviar(p.value["acao"], p.value["entrada"], f"{conversa}:{p.id}")
        return None if pausas else r["messages"][-1].content   # None: ainda esperando resultados
# [/livro:ag_msg_execucao]
