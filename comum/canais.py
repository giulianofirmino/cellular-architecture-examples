"""Canais nomeados (`compra-ingressos.inbound`, `carrinho-compras.outbound`...) sem expor o broker.

`@consumir("canal")` registra o handler de um canal; `publicar("canal", mensagem)` grava nele.
Na implementação, cada ecossistema liga essas duas funções ao seu broker (Kafka, RabbitMQ,
RabbitMQ Streams) — é o que os exemplos do livro chamam de canal de entrada e de saída.
"""
from __future__ import annotations

from datetime import timedelta
from typing import Awaitable, Callable

from comum.mensagens import Mensagem

Handler = Callable[[Mensagem], "Awaitable[object] | object"]   # síncrono ou assíncrono: o resultado é aguardado se for awaitable
HANDLERS: dict[str, Handler] = {}


def consumir(canal: str, handler: Handler | None = None):
    """Registra o handler do canal. Use como decorador (`@consumir("x.inbound")`) ou chamada direta."""
    def registrar(h: Handler) -> Handler:
        HANDLERS[canal] = h
        return h
    return registrar(handler) if handler else registrar


async def publicar(canal: str, mensagem, headers: dict | None = None, atraso: float = 0, chave: str | None = None):
    """Grava a mensagem no canal; `atraso` em segundos, `chave` define a ordem (partição/stream)."""
    raise NotImplementedError(f"publicar em {canal}: ligar ao broker do ecossistema")


async def agendar(canal: str, mensagem, em: timedelta):
    """Entrega a mensagem no canal depois do prazo (timeouts de negócio)."""
    await publicar(canal, mensagem, atraso=em.total_seconds())
