"""Composição da Compra de Ingressos (Request-Driven): o núcleo ligado aos adaptadores deste estilo.

A porta Comandos da orquestração vira chamadas: pagamento por HTTP com callback, emissão por
gRPC com resposta na hora. O resultado de cada passo volta para o mesmo ConduzirCompra.
"""
from __future__ import annotations

from nosso_cinema.compra_ingressos.aplicacao import (CancelarCompra, ConcluirCompra, ConduzirCompra,
                                                        ConfirmarCompra, CriarCompra, ReservarAssentos)
from nosso_cinema.memoria import AgendaEmMemoria, ComprasEmMemoria, EventosEmMemoria, RepositorioEmMemoria

from .adaptadores.entrada import http
from .adaptadores.saida.carrinho import PagamentosPorCallback
from .adaptadores.saida.emissao import EmissaoGrpc
from .adaptadores.saida.gestao_filmes import GestaoFilmesGrpc


class ComandosPorChamada:
    """Porta Comandos: cada contexto de destino é uma chamada a um serviço."""

    def __init__(self, **por_contexto):
        self.por_contexto = por_contexto

    async def enviar(self, destino, tipo, dados, correlacao=None):
        await self.por_contexto[destino].enviar(destino, tipo, dados, correlacao)


class EventosParaOrquestracao(EventosEmMemoria):
    """Porta Eventos sem canais: o resultado da reserva vai direto à orquestração, no processo."""

    def __init__(self):
        super().__init__()
        self.conduzir = None

    async def publicar(self, evento, correlacao=None):
        await super().publicar(evento, correlacao)
        if evento.tipo in ("AssentosReservados", "ReservaRecusada"):
            await self.conduzir.executar(evento.tipo, evento.kind, evento.dados(), correlacao or evento.compra_id)


def montar(callbacks, configuracao, compras=None):
    compras, eventos = compras or ComprasEmMemoria(), EventosParaOrquestracao()   # PostgreSQL no deploy
    acl = GestaoFilmesGrpc()
    conduzir = None

    async def ao_responder(tipo, kind, dados, correlacao):
        await conduzir.executar(tipo, kind, dados, correlacao)

    comandos = ComandosPorChamada(pagamentos=PagamentosPorCallback(), ingressos=EmissaoGrpc(ao_responder))
    conduzir = ConduzirCompra(RepositorioEmMemoria(), compras, comandos, AgendaEmMemoria(),
                              ConfirmarCompra(compras, eventos), ConcluirCompra(compras, eventos),
                              CancelarCompra(compras, eventos))
    eventos.conduzir = conduzir
    http.rotas(CriarCompra(compras, eventos, acl), ReservarAssentos(compras, eventos, acl), conduzir,
               callbacks, configuracao)
    return conduzir
