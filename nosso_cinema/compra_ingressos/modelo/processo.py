"""Processo da compra: a regra de orquestração (SAGA) da Compra de Ingressos.

Diz, para cada resultado que chega de outro contexto, qual é o próximo passo e o que compensar.
É modelo de domínio: não sabe se o passo vira uma chamada HTTP, um comando num canal ou um sinal.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import timedelta

from nosso_cinema.comum.modelo import Agregado

PRAZO_DA_ETAPA = timedelta(minutes=5)


@dataclass(frozen=True)
class Passo:
    contexto: str                                # pagamentos, ingressos, compras
    comando: str                                 # AprovarPagamento, EmitirIngressos...


# [livro:processo_regras]
# resultado recebido -> próximo passo
PROXIMO = {
    "AssentosReservados": Passo("pagamentos", "AprovarPagamento"),
    "PagamentoAprovado": Passo("ingressos", "EmitirIngressos"),
}
# recusa recebida (kind: error) -> compensações, além de cancelar a compra
COMPENSAR = {
    "ReservaRecusada": [],                                            # nada a desfazer fora da Compra
    "PagamentoRecusado": [],
    "EmissaoRecusada": [Passo("pagamentos", "EstornarPagamento")],    # desfaz o pagamento
    "PrazoExpirado": [],
}
FINAL = "IngressosEmitidos"
# [/livro:processo_regras]


@dataclass(frozen=True)
class Decisao:
    passos: list[Passo] = field(default_factory=list)
    confirmar: bool = False                      # pagamento aprovado: grava CompraConfirmada
    concluir: bool = False                       # ingressos emitidos: grava CompraConcluida
    cancelar: bool = False                       # libera os assentos e grava CompraCancelada


@dataclass
class ProcessoDeCompra(Agregado):
    id: str                                                           # correlationid do fluxo
    compra_id: str
    etapas: list[str] = field(default_factory=list)
    tratados: set[str] = field(default_factory=set)                   # ids das mensagens já tratadas
    encerrado: bool = False

    # [livro:processo_avancar]
    def avancar(self, tipo: str, kind: str, mensagem_id: str | None = None) -> Decisao:
        """Registra o resultado recebido e decide o que fazer a seguir.
        Uma mensagem repetida, ou que chega depois do fim, não produz nada (idempotência)."""
        if self.encerrado or (mensagem_id and mensagem_id in self.tratados):
            return Decisao()
        if mensagem_id:
            self.tratados.add(mensagem_id)
        self.etapas.append(tipo)
        if kind == "error" or tipo == "PrazoExpirado":
            self.encerrado = True
            return Decisao(passos=COMPENSAR.get(tipo, []), cancelar=True)
        if tipo == FINAL:
            self.encerrado = True
            return Decisao(concluir=True)
        return Decisao(passos=[PROXIMO[tipo]] if tipo in PROXIMO else [], confirmar=tipo == "PagamentoAprovado")
    # [/livro:processo_avancar]
