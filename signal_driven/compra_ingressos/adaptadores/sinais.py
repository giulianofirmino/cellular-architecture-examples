"""Adaptadores da Compra de Ingressos em Signal-Driven: a orquestração por sinais.

O Orchestration Control é o mesmo ConduzirCompra do núcleo: os comandos saem como sinais
(ComandosComoSinais) e os resultados chegam como sinais declarados.
"""
from __future__ import annotations

from comum.sinais import ComandosComoSinais, EventosComoSinais
from nosso_cinema.compra_ingressos.aplicacao import (CancelarCompra, ConcluirCompra, ConduzirCompra,
                                                     ConfirmarCompra, ConsultarCompra, SuspenderComprasDoCpf)
from signals import Cell, Signal, SignalClient

RESULTADOS = ("PagamentoAprovado", "PagamentoRecusado", "PagamentoIndisponivel", "IngressosEmitidos", "EmissaoRecusada")


# [livro:sd_executor]
CELULA = (Cell.named("compra-ingressos")
              .in_group("Vendas")
              .interested_in("CancelarCompra", "ConsultarSituacaoCompra"))   # quem executa declara só o nome
# [/livro:sd_executor]
CELULA = (CELULA                                                             # e a orquestração da compra
              .emits("CompraCriada", "AssentosReservados", "CompraConfirmada", "CompraConcluida", "CompraCancelada",
                     "AprovarPagamento", "EmitirIngressos", "EstornarPagamento", "SituacaoCompra")
              .interested_in(*RESULTADOS, "FraudeDetectada"))


async def conectar() -> SignalClient:
    return await SignalClient.connect(CELULA)


def receber(signals: SignalClient, conduzir: ConduzirCompra, cancelar: CancelarCompra,
            consultar: ConsultarCompra, suspender: SuspenderComprasDoCpf) -> None:
    for tipo in RESULTADOS:
        signals.on(tipo, lambda s, tipo=tipo: conduzir.executar(tipo, s.kind, s.data, s.correlationid, s.id))
    signals.on("CancelarCompra", lambda c: cancelar.executar(c.get("compraId"), c.get("motivo"), c.correlationid))

    # [livro:sd_resultado]
    async def consultar_situacao(c: Signal) -> None:
        compra = await consultar.executar(c.get("compraId"))
        await signals.emit(Signal.result("SituacaoCompra", correlationid=c.correlationid,
                                         data={"compraId": c.get("compraId"), "situacao": compra.situacao.value}))

    signals.on("ConsultarSituacaoCompra", consultar_situacao)
    # [/livro:sd_resultado]
    # [livro:sd_alerta_compra]
    # Compra de Ingressos: deixa de aceitar compras desse CPF
    signals.on("FraudeDetectada", lambda s: suspender.executar(s.get("cpf"), s.correlationid))
    # [/livro:sd_alerta_compra]
    signals.start()


async def montar(compras, processos, agenda):
    signals = await conectar()
    eventos = EventosComoSinais(signals)
    cancelar = CancelarCompra(compras, eventos)
    conduzir = ConduzirCompra(processos, compras, ComandosComoSinais(signals), agenda,     # comandos como sinais
                              ConfirmarCompra(compras, eventos), ConcluirCompra(compras, eventos), cancelar)
    receber(signals, conduzir, cancelar, ConsultarCompra(compras), SuspenderComprasDoCpf(compras, eventos))
    return signals
