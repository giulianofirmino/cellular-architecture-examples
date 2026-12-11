"""Adaptadores do Carrinho de Compras em Signal-Driven: executa os comandos de pagamento recebidos como sinais."""
from __future__ import annotations

from comum.sinais import EventosComoSinais
from nosso_cinema.carrinho_compras.aplicacao import (AprovarPagamento, EstornarPagamento, GatewayIndisponivel,
                                                     ReterPagamentosDoCpf)
from signals import Cell, Signal, SignalClient


CELULA = (Cell.named("carrinho-compras")
              .in_group("Vendas")
              .emits("PagamentoAprovado", "PagamentoRecusado", "PagamentoEstornado", "PagamentoIndisponivel")
              .interested_in("AprovarPagamento", "EstornarPagamento", "FraudeDetectada"))


async def conectar() -> SignalClient:
    return await SignalClient.connect(CELULA)


def receber(signals: SignalClient, aprovar: AprovarPagamento, estornar: EstornarPagamento,
            reter: ReterPagamentosDoCpf) -> None:
    # [livro:sd_falha]
    async def aprovar_pagamento(c: Signal) -> None:
        try:
            await aprovar.executar(c.get("compraId"), c.get("valor"), chave=c.id, correlacao=c.correlationid)
        except GatewayIndisponivel as falha:                     # problema técnico: kind failure
            await signals.emit(Signal.failure("PagamentoIndisponivel", correlationid=c.correlationid,
                                              data={"compraId": c.get("compraId"), "motivo": str(falha)}))

    signals.on("AprovarPagamento", aprovar_pagamento)
    # [/livro:sd_falha]
    # [livro:sd_comando]
    # Carrinho de Compras: declarou interesse no comando e o executa
    signals.on("EstornarPagamento", lambda comando: estornar.executar(comando.get("compraId"), comando.correlationid))
    # [/livro:sd_comando]
    # [livro:sd_alerta_carrinho]
    # Carrinho de Compras: retém os pagamentos pendentes para análise
    signals.on("FraudeDetectada", lambda s: reter.executar(s.get("cpf")))
    # [/livro:sd_alerta_carrinho]
    signals.start()


async def montar(pagamentos, gateway, processados):
    signals = await conectar()
    eventos = EventosComoSinais(signals)
    receber(signals, AprovarPagamento(pagamentos, gateway, eventos, processados),
            EstornarPagamento(pagamentos, gateway, eventos), ReterPagamentosDoCpf(pagamentos))
    return signals
