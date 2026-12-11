"""Portas usadas pelos casos de uso de todos os contextos.

A camada de aplicação depende só destas interfaces; cada arquitetura as implementa nos seus
adaptadores: um tópico do Kafka, um Event Store, uma caixa de entrada, o Signal Client ou a memória.
"""
from __future__ import annotations

from typing import Protocol, TypeVar

from .modelo import EventoDeDominio

A = TypeVar("A")


class Repositorio(Protocol[A]):
    async def por_id(self, id: str) -> A | None: ...

    async def salvar(self, agregado: A) -> None:
        """Grava com concorrência otimista pela `versao`. Os eventos pendentes do agregado ainda
        estão nele: um repositório com Outbox ou Event Sourcing os grava na mesma operação."""


class Eventos(Protocol):
    """Para onde vão os resultados: eventos e recusas (kind: error)."""

    async def publicar(self, evento: EventoDeDominio, correlacao: str | None = None) -> None: ...


class Comandos(Protocol):
    """Para onde vão os comandos que um processo envia a outro contexto."""

    async def enviar(self, destino: str, tipo: str, dados: dict, correlacao: str | None = None) -> None: ...


class ConflitoDeVersao(Exception):
    """Outra operação gravou o agregado depois da versão lida."""
