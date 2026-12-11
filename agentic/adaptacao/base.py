"""As duas pontas que mudam: a Saída, por onde o agente envia, e o consumidor, por onde ele é acordado."""
from __future__ import annotations

from typing import Protocol

from agentic.mensageria import Execucao


# [livro:ad_saida]
class Saida(Protocol):
    """O que o agente envia, em cada arquitetura, com a correlação da conversa e da pausa."""
    async def acao(self, nome: str, entrada: dict, correlacao: str) -> None: ...     # pedir que algo aconteça
    async def resposta(self, conversa: str, texto: str) -> None: ...                # responder a uma pergunta
    async def prazo(self, correlacao: str, segundos: float) -> None: ...             # acordar o agente depois
# [/livro:ad_saida]


# [livro:ad_consumidor]
class ConsumidorDoAgente:
    """Dirige o grafo a partir das mensagens: pergunta inicia, resultado retoma, prazo encerra a espera."""

    def __init__(self, execucao: Execucao, saida: Saida, vistas, prazo: float = 60):
        self.execucao, self.saida, self.vistas, self.prazo = execucao, saida, vistas, prazo
        execucao.enviar = self._enviar                     # a ferramenta que pausa usa a Saída da arquitetura

    async def _enviar(self, acao: str, entrada: dict, correlacao: str) -> None:
        await self.saida.acao(acao, entrada, correlacao)
        await self.saida.prazo(correlacao, self.prazo)     # se nada chegar, o agente não fica parado para sempre

    async def receber(self, msg: dict) -> None:
        if not await self.vistas.primeira_vez(msg["id"]):  # reentrega: o grafo não avança duas vezes
            return
        if msg["kind"] == "question":
            conversa = msg["correlationid"]
            texto = await self.execucao.iniciar(conversa, msg["data"]["texto"])
        elif await self.execucao.espera(msg["correlationid"]):   # só o que responde a uma pausa deste agente
            conversa = msg["correlationid"].rpartition(":")[0]
            resultado = ({"tipo": "SemRetorno"} if msg["type"] == "PrazoEsgotado"
                         else {"tipo": msg["type"], "natureza": msg["kind"], **msg["data"]})
            texto = await self.execucao.retomar(msg["correlationid"], resultado)
        else:
            return                                         # resultado atrasado de uma pausa já encerrada
        if texto:
            await self.saida.resposta(conversa, texto)
# [/livro:ad_consumidor]
