"""Portas da Compra de Ingressos: o que os casos de uso precisam e os adaptadores implementam."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Protocol

from nosso_cinema.comum.modelo import Dinheiro
from nosso_cinema.comum.portas import Comandos, Eventos, Repositorio  # noqa: F401

from ..modelo import Compra, ProcessoDeCompra


@dataclass(frozen=True)
class SessaoParaCompra:
    """A Sessão no modelo da Compra (ACL): só o que a compra precisa saber dela."""
    id: str
    preco: Dinheiro
    ocupados: frozenset[str]
    classificacao: str = "L"


# [livro:acl_contrato]
# contrato que a Compra de Ingressos declara, igual no monólito e nos microsserviços
class GestaoFilmes(Protocol):
    async def sessao(self, sessao_id: str) -> SessaoParaCompra | None: ...
# [/livro:acl_contrato]


class Compras(Repositorio[Compra], Protocol):
    async def da_sessao(self, sessao_id: str) -> list[Compra]: ...
    async def do_cpf(self, cpf: str) -> list[Compra]: ...


class Processos(Repositorio[ProcessoDeCompra], Protocol):
    pass


class Agenda(Protocol):
    """Prazos de negócio: entrega um aviso de prazo expirado se o fluxo não avançar a tempo."""
    async def agendar(self, correlacao: str, compra_id: str, em: timedelta) -> None: ...
