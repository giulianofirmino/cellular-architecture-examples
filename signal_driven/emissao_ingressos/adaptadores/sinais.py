"""Adaptadores da Emissão de Ingressos em Signal-Driven: a declaração, os receptores e a emissão.

A entrada são os sinais declarados; a saída é a porta Eventos, que emite cada evento do domínio
como um sinal (comum/sinais.py). Os casos de uso são os do núcleo.
"""
from __future__ import annotations

from comum.sinais import EventosComoSinais
from nosso_cinema.emissao_ingressos.aplicacao import CancelarIngressos, EmitirIngressos
from nosso_cinema.emissao_ingressos.aplicacao.coreografia import CancelarAposEstorno, SuspenderEmissoesDoCpf
from signals import Cell, SignalClient


CELULA = (Cell.named("emissao-ingressos")
              .in_group("Vendas")
              .emits("IngressosEmitidos", "IngressoCancelado", "EmissaoRecusada")
              .interested_in("EmitirIngressos", "CompraCancelada", "FraudeDetectada"))


async def conectar() -> SignalClient:
    return await SignalClient.connect(CELULA)


def receber(signals: SignalClient, emitir: EmitirIngressos, cancelar: CancelarAposEstorno,
            suspender: SuspenderEmissoesDoCpf) -> None:
    # o comando da orquestração traz a sessão e os assentos da compra
    signals.on("EmitirIngressos", lambda c: emitir.executar(c.get("compraId"), c.get("sessaoId"), c.get("assentos"),
                                                             c.correlationid))
    signals.on("CompraCancelada", lambda s: cancelar.executar(s.get("compraId"), s.correlationid))
    # [livro:sd_alerta_emissao]
    # Emissão de Ingressos: suspende a emissão de ingressos para o CPF
    signals.on("FraudeDetectada", lambda s: suspender.executar(s.get("cpf"), s.get("validoAte")))
    # [/livro:sd_alerta_emissao]
    signals.start()


async def montar(mapas, bloqueios):
    signals = await conectar()
    eventos = EventosComoSinais(signals)
    receber(signals, EmitirIngressos(mapas, eventos),                     # o resultado sai como sinal
            CancelarAposEstorno(CancelarIngressos(mapas, eventos)), SuspenderEmissoesDoCpf(bloqueios))
    return signals
