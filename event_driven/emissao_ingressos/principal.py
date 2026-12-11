"""Composição da Emissão de Ingressos (Event-Driven)."""
from __future__ import annotations

from comum.eventos import EventosNoKafka
from comum.kafka import producer
from nosso_cinema.emissao_ingressos.aplicacao import CancelarIngressos, EmitirIngressos

from .adaptadores.entrada.consumidores import ConsumidorDeCompras, ConsumidorDePagamentos
from .adaptadores.saida.sessoes import ReservasPostgres
from nosso_cinema.emissao_ingressos.aplicacao.coreografia import CancelarAposEstorno, EmitirAposPagamento, GuardarReserva


def montar(db, mapas, processados):
    eventos = EventosNoKafka(producer, "emissao-ingressos.outbound", "emissao-ingressos-msrv")
    reservas = ReservasPostgres(db)
    emitir = EmitirAposPagamento(reservas, EmitirIngressos(mapas, eventos))
    cancelar = CancelarAposEstorno(CancelarIngressos(mapas, eventos))
    return ConsumidorDeCompras(GuardarReserva(reservas)), ConsumidorDePagamentos(emitir, cancelar, processados)
