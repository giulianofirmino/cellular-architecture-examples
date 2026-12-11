"""Composição da Compra de Ingressos (Event-Driven): o núcleo com a propagação escolhida.

Uma só linha decide como os eventos saem: Outbox (padrão), CDC, Event Sourcing no EventStoreDB
ou o Kafka como store. Os casos de uso e o modelo são os mesmos nos quatro casos.
"""
from __future__ import annotations

from comum.eventos import SemPublicacao
from nosso_cinema.compra_ingressos.aplicacao import (CancelarComprasSessao, ConfirmarCompra, CriarCompra,
                                                        ExpirarCompra, ReservarAssentos)

from .adaptadores.entrada.jobs import Expirador
from .adaptadores.saida.event_store import ComprasNoEventStore
from .adaptadores.saida.kafka import eventos_da_compra
from .adaptadores.saida.postgres import ComprasComOutbox, ComprasParaCdc, PrazosPostgres


def montar(pool, eventstore, gestao_filmes, propagacao="outbox"):
    compras, eventos = {
        "outbox": (ComprasComOutbox(pool), SemPublicacao()),              # o publicador do outbox leva ao Kafka
        "cdc": (ComprasParaCdc(pool), SemPublicacao()),                   # o Debezium leva ao Kafka
        "event_sourcing": (ComprasNoEventStore(eventstore), SemPublicacao()),   # o PublicadorDoEventStore leva
        "direto": (ComprasParaCdc(pool), eventos_da_compra()),            # dual write: só para comparação
    }[propagacao]
    return {
        "criar": CriarCompra(compras, eventos, gestao_filmes),
        "reservar": ReservarAssentos(compras, eventos, gestao_filmes),
        "confirmar": ConfirmarCompra(compras, eventos),
        "cancelar_da_sessao": CancelarComprasSessao(compras, eventos),
        "expirador": Expirador(PrazosPostgres(pool), ExpirarCompra(compras, eventos)),
    }
