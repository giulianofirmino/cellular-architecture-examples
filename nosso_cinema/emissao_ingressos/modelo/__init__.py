"""Modelo de domínio da Emissão de Ingressos.

O agregado é o MapaEmissao de uma sessão: é ele que garante que um assento não seja emitido
duas vezes, mesmo com compras concorrentes. Cada Ingresso é identificado pelo código do QR.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum

from nosso_cinema.comum.modelo import Agregado, EventoDeDominio, Recusa, RegraDeNegocio


class SituacaoDoIngresso(str, Enum):
    EMITIDO = "EMITIDO"
    CANCELADO = "CANCELADO"
    SUSPENSO = "SUSPENSO"


@dataclass
class Ingresso:
    codigo: str                                  # conteúdo do QR
    compra_id: str
    sessao_id: str
    assento: str
    situacao: SituacaoDoIngresso = SituacaoDoIngresso.EMITIDO


@dataclass(frozen=True)
class IngressosEmitidos(EventoDeDominio):
    compra_id: str
    sessao_id: str
    ingressos: list[str]                         # códigos
    assentos: list[str]


@dataclass(frozen=True)
class IngressoCancelado(EventoDeDominio):
    compra_id: str
    codigo: str
    assento: str


@dataclass(frozen=True)
class EmissaoRecusada(Recusa):
    compra_id: str
    code: str
    message: str


class AssentosJaEmitidos(RegraDeNegocio):
    codigo = "ASSENTOS_INDISPONIVEIS"


def codigo_do_ingresso(sessao_id: str, assento: str, compra_id: str) -> str:
    """Determinístico: emitir de novo a mesma compra gera os mesmos códigos (idempotência)."""
    return hashlib.sha256(f"{sessao_id}:{assento}:{compra_id}".encode()).hexdigest()[:16]


@dataclass
class MapaEmissao(Agregado):
    id: str                                      # sessaoId
    ingressos: dict[str, Ingresso] = field(default_factory=dict)       # assento -> ingresso

    def emitir(self, compra_id: str, assentos: list[str]) -> IngressosEmitidos:
        if ja := [a for a in assentos if a in self.ingressos and self.ingressos[a].compra_id != compra_id
                  and self.ingressos[a].situacao != SituacaoDoIngresso.CANCELADO]:
            raise AssentosJaEmitidos(f"os assentos {' e '.join(ja)} da sessão {self.id} já foram emitidos")
        codigos = []
        for assento in assentos:
            atual = self.ingressos.get(assento)
            if atual is None or atual.compra_id != compra_id or atual.situacao == SituacaoDoIngresso.CANCELADO:
                self.ingressos[assento] = Ingresso(codigo_do_ingresso(self.id, assento, compra_id),
                                                   compra_id, self.id, assento)
            codigos.append(self.ingressos[assento].codigo)
        return self.registrar(IngressosEmitidos(compra_id, self.id, codigos, list(assentos)))

    def cancelar_da_compra(self, compra_id: str) -> list[IngressoCancelado]:
        cancelados = []
        for i in self.ingressos.values():
            if i.compra_id == compra_id and i.situacao == SituacaoDoIngresso.EMITIDO:
                i.situacao = SituacaoDoIngresso.CANCELADO
                cancelados.append(self.registrar(IngressoCancelado(compra_id, i.codigo, i.assento)))
        return cancelados

    def da_compra(self, compra_id: str) -> list[Ingresso]:
        return [i for i in self.ingressos.values() if i.compra_id == compra_id]
