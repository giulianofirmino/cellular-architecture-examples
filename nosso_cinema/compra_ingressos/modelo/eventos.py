"""Eventos e recusas da Compra de Ingressos."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from nosso_cinema.comum.modelo import EventoDeDominio, Recusa


@dataclass(frozen=True)
class CompraCriada(EventoDeDominio):
    compra_id: str
    cliente_id: str
    sessao_id: str
    cpf: str | None = None


@dataclass(frozen=True)
class AssentosReservados(EventoDeDominio):
    compra_id: str
    sessao_id: str
    assentos: list[str]
    valor: int                                   # centavos
    ingressos: list[dict]                        # [{assento, tipo, valor}]: o que a projeção precisa


@dataclass(frozen=True)
class CompraConfirmada(EventoDeDominio):
    compra_id: str
    cliente_id: str
    sessao_id: str
    assentos: list[str]
    valor: int


@dataclass(frozen=True)
class CompraCancelada(EventoDeDominio):
    compra_id: str
    sessao_id: str
    assentos: list[str]
    motivo: str


@dataclass(frozen=True)
class CompraExpirada(EventoDeDominio):
    compra_id: str
    sessao_id: str
    assentos: list[str]
    expirada_em: datetime


@dataclass(frozen=True)
class CompraSuspensa(EventoDeDominio):
    compra_id: str
    motivo: str


@dataclass(frozen=True)
class CompraConcluida(EventoDeDominio):
    compra_id: str


@dataclass(frozen=True)
class ReservaRecusada(Recusa):
    compra_id: str
    code: str
    motivo: str
