"""Núcleo compartilhado (Shared Kernel) dos modelos de domínio do Nosso Cinema.

Só tipos do domínio: nada aqui conhece HTTP, banco de dados ou mensageria.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, fields
from datetime import datetime, timezone
from uuid import uuid4


def agora() -> datetime:
    return datetime.now(timezone.utc)


def novo_id() -> str:
    return str(uuid4())


def _camel(nome: str) -> str:
    return re.sub(r"_([a-z])", lambda m: m.group(1).upper(), nome)


@dataclass(frozen=True)
class EventoDeDominio:
    """Fato do domínio. O nome da classe é o `type` do envelope; `kind` diz a natureza."""

    kind = "event"

    @property
    def tipo(self) -> str:
        return type(self).__name__

    def dados(self) -> dict:
        """O conteúdo do evento como o `data` do envelope, com os nomes do livro (camelCase)."""
        def valor(v):
            if isinstance(v, (list, tuple)):
                return [valor(x) for x in v]
            if hasattr(v, "__dataclass_fields__"):
                return {_camel(f.name): valor(getattr(v, f.name)) for f in fields(v)}
            if isinstance(v, datetime):
                return v.isoformat()
            return v
        return {_camel(f.name): valor(getattr(self, f.name)) for f in fields(self)}


@dataclass(frozen=True)
class Recusa(EventoDeDominio):
    """Recusa de uma regra de negócio: um fato do domínio com `kind: error`, que não se repete."""

    kind = "error"


class RegraDeNegocio(Exception):
    """Uma regra impediu a operação; o caso de uso a transforma em uma Recusa."""

    codigo = "REGRA_DE_NEGOCIO"


@dataclass(frozen=True)
class Dinheiro:
    centavos: int

    def __add__(self, outro: Dinheiro) -> Dinheiro:
        return Dinheiro(self.centavos + outro.centavos)

    def metade(self) -> Dinheiro:
        return Dinheiro(self.centavos // 2)

    @staticmethod
    def de_reais(reais: float) -> Dinheiro:
        return Dinheiro(round(reais * 100))


@dataclass
class Agregado:
    """Raiz de agregado: acumula os eventos que as suas operações produzem."""

    versao: int = field(default=0, kw_only=True)
    _eventos: list = field(default_factory=list, init=False, repr=False, compare=False)

    def registrar(self, evento: EventoDeDominio) -> EventoDeDominio:
        self._eventos.append(evento)
        return evento

    @property
    def eventos_pendentes(self) -> list[EventoDeDominio]:
        """O que as operações produziram e ainda não foi gravado: lido pelos repositórios com
        Outbox ou Event Sourcing, que gravam o estado e os eventos na mesma operação."""
        return list(self._eventos)

    def retirar_eventos(self) -> list[EventoDeDominio]:
        eventos, self._eventos = self._eventos, []
        return eventos
