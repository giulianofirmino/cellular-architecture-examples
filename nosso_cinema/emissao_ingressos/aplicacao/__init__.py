"""Casos de uso e portas da Emissão de Ingressos."""
from __future__ import annotations

from typing import Protocol

from nosso_cinema.comum.modelo import RegraDeNegocio
from nosso_cinema.comum.portas import Eventos, Repositorio

from ..modelo import EmissaoRecusada, Ingresso, MapaEmissao


class Mapas(Repositorio[MapaEmissao], Protocol):
    async def da_compra(self, compra_id: str) -> MapaEmissao | None: ...


# [livro:emitir_ingressos]
class EmitirIngressos:
    """Emite os ingressos de uma compra paga. Assentos já emitidos para outra compra: EmissaoRecusada."""

    # [omitir]
    def __init__(self, mapas: Mapas, eventos: Eventos):
        self.mapas, self.eventos = mapas, eventos

    # [/omitir]
    async def executar(self, compra_id: str, sessao_id: str, assentos: list[str],
                       correlacao: str | None = None) -> list[str]:
        mapa = await self.mapas.por_id(sessao_id) or MapaEmissao(id=sessao_id)
        try:
            evento = mapa.emitir(compra_id, assentos)
        except RegraDeNegocio as recusa:                                 # recusa de negócio: kind error
            await self.eventos.publicar(EmissaoRecusada(compra_id, recusa.codigo, str(recusa)), correlacao)
            return []
        await self.mapas.salvar(mapa)                                    # falha se outra emissão gravou antes
        mapa.retirar_eventos()
        await self.eventos.publicar(evento, correlacao)
        return evento.ingressos
# [/livro:emitir_ingressos]


class CancelarIngressos:
    def __init__(self, mapas: Mapas, eventos: Eventos):
        self.mapas, self.eventos = mapas, eventos

    async def executar(self, compra_id: str, correlacao: str | None = None) -> int:
        mapa = await self.mapas.da_compra(compra_id)
        if mapa is None:
            return 0
        cancelados = mapa.cancelar_da_compra(compra_id)
        await self.mapas.salvar(mapa)
        mapa.retirar_eventos()
        for evento in cancelados:
            await self.eventos.publicar(evento, correlacao)
        return len(cancelados)


class ConsultarIngressos:
    def __init__(self, mapas: Mapas):
        self.mapas = mapas

    async def executar(self, compra_id: str) -> list[Ingresso]:
        mapa = await self.mapas.da_compra(compra_id)
        return mapa.da_compra(compra_id) if mapa else []
