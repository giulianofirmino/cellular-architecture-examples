"""Modelo de domínio do Carrinho de Compras: o Pagamento de uma compra."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from nosso_cinema.comum.modelo import Agregado, Dinheiro, EventoDeDominio, Recusa, RegraDeNegocio, agora, novo_id


class SituacaoDoPagamento(str, Enum):
    PENDENTE = "PENDENTE"
    APROVADO = "APROVADO"
    RECUSADO = "RECUSADO"
    ESTORNADO = "ESTORNADO"
    RETIDO = "RETIDO"                            # em análise, por alerta de fraude


@dataclass(frozen=True)
class TransacaoDePagamento:
    """O registro da operação feita com o meio de pagamento."""
    codigo_autorizacao: str
    data: datetime


@dataclass(frozen=True)
class PagamentoAprovado(EventoDeDominio):
    compra_id: str
    pagamento_id: str
    valor: int


@dataclass(frozen=True)
class PagamentoRecusado(Recusa):
    compra_id: str
    pagamento_id: str
    code: str
    motivo: str


@dataclass(frozen=True)
class PagamentoEstornado(EventoDeDominio):
    compra_id: str
    pagamento_id: str
    valor: int


class PagamentoJaFinalizado(RegraDeNegocio):
    codigo = "PAGAMENTO_JA_FINALIZADO"


class EstornoNaoPermitido(RegraDeNegocio):
    codigo = "ESTORNO_NAO_PERMITIDO"


@dataclass
class Pagamento(Agregado):
    id: str
    compra_id: str
    valor: Dinheiro
    forma: str = "CARTAO"
    cpf: str | None = None
    correlacao: str | None = None                # o fluxo a que o resultado do gateway volta
    callback: str | None = None                  # Request-Driven assíncrono: a quem avisar
    situacao: SituacaoDoPagamento = SituacaoDoPagamento.PENDENTE
    transacao: TransacaoDePagamento | None = None

    @staticmethod
    def criar(compra_id: str, valor: Dinheiro, forma: str = "CARTAO", cpf: str | None = None,
              correlacao: str | None = None, callback: str | None = None) -> Pagamento:
        return Pagamento(id=novo_id(), compra_id=compra_id, valor=valor, forma=forma, cpf=cpf,
                         correlacao=correlacao, callback=callback)

    @property
    def aprovado(self) -> bool:
        return self.situacao == SituacaoDoPagamento.APROVADO

    def registrar_resultado(self, autorizado: bool, codigo_autorizacao: str | None = None,
                            motivo: str = "RECUSADO_PELO_EMISSOR") -> EventoDeDominio:
        """Aplica a resposta do gateway: aprovado, com a transação, ou recusado (kind: error)."""
        if self.situacao != SituacaoDoPagamento.PENDENTE:
            raise PagamentoJaFinalizado(f"pagamento {self.id} está {self.situacao.value}")
        if autorizado:
            self.situacao = SituacaoDoPagamento.APROVADO
            self.transacao = TransacaoDePagamento(codigo_autorizacao or "", agora())
            return self.registrar(PagamentoAprovado(self.compra_id, self.id, self.valor.centavos))
        self.situacao = SituacaoDoPagamento.RECUSADO
        return self.registrar(PagamentoRecusado(self.compra_id, self.id, motivo, "pagamento não autorizado"))

    def estornar(self) -> PagamentoEstornado:
        if self.situacao != SituacaoDoPagamento.APROVADO:
            raise EstornoNaoPermitido(f"pagamento {self.id} está {self.situacao.value}")
        self.situacao = SituacaoDoPagamento.ESTORNADO
        return self.registrar(PagamentoEstornado(self.compra_id, self.id, self.valor.centavos))

    def reter(self) -> None:
        if self.situacao == SituacaoDoPagamento.PENDENTE:
            self.situacao = SituacaoDoPagamento.RETIDO
