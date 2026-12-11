"""Casos de uso da Generative Cell (Atendimento): iguais em todos os estilos.

O modelo da célula é cognitivo (o LLM) e de memória (as conversas), atrás das portas Llm e
Memorias. Para agir no domínio, o agente usa ferramentas, que são outra porta: cada estilo as
implementa como chamada, comando ou sinal.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from nosso_cinema.comum.modelo import EventoDeDominio


@dataclass(frozen=True)
class RespostaAtendimentoCliente(EventoDeDominio):
    """O agente não muda estado e não publica eventos: devolve uma resposta à pergunta."""
    kind = "answer"
    conversa_id: str
    texto: str


class Llm(Protocol):
    async def responder(self, memoria: list, mensagem: str, trechos: list | None = None) -> dict: ...
    async def redigir(self, objetivo: str, compra: dict) -> str: ...


class Memorias(Protocol):
    async def de(self, cliente_id: str) -> list: ...
    async def registrar(self, cliente_id: str, mensagem: str, resposta: str) -> None: ...


class Ferramentas(Protocol):
    async def reservar_assentos(self, compra_id: str, assentos: list[str], correlacao: str | None) -> None: ...


# [livro:248]
# [livro:251]
# [livro:252]
class Atender:
    # [omitir]
    def __init__(self, llm: Llm, memorias: Memorias, ferramentas: Ferramentas | None = None):
        self.llm, self.memorias, self.ferramentas = llm, memorias, ferramentas

    # [/omitir]
    async def executar(self, cliente_id: str, mensagem: str, correlacao: str | None = None,
                       trechos: list | None = None) -> str:
        memoria = await self.memorias.de(cliente_id)
        resposta = await self.llm.responder(memoria=memoria, mensagem=mensagem, trechos=trechos)   # RAG
        await self.memorias.registrar(cliente_id, mensagem, resposta["texto"])
        if resposta.get("reservar") and self.ferramentas:             # ação no domínio: pela ferramenta
            await self.ferramentas.reservar_assentos(**resposta["reservar"], correlacao=correlacao)
        return resposta["texto"]
# [/livro:252]
# [/livro:251]
# [/livro:248]


class OferecerAjuda:
    def __init__(self, llm: Llm):
        self.llm = llm

    # [livro:250]
    async def executar(self, compra: dict) -> str:
        return await self.llm.redigir(objetivo="oferecer ajuda para concluir a compra", compra=compra)
    # [/livro:250]
