"""Casos de uso e portas do Carrinho de Compras.

A cobrança é feita por um gateway externo. A Abstraction Cell esconde o gateway atrás da
porta GatewayDePagamento: síncrono (cobrar_agora) ou assíncrono, com o resultado por webhook.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Protocol

from nosso_cinema.comum.modelo import Dinheiro, RegraDeNegocio
from nosso_cinema.comum.portas import Eventos, Repositorio

from ..modelo import Pagamento


@dataclass(frozen=True)
class RespostaDoGateway:
    autorizado: bool
    codigo_autorizacao: str | None = None
    motivo: str = "RECUSADO_PELO_EMISSOR"


class GatewayIndisponivel(Exception):
    """Problema técnico: o gateway não respondeu. Não é uma recusa do negócio."""


class GatewayDePagamento(Protocol):
    async def cobrar_agora(self, pagamento: Pagamento, idempotency_key: str) -> RespostaDoGateway: ...
    async def cobrar(self, pagamento: Pagamento, callback: str, idempotency_key: str) -> None: ...
    async def estornar(self, pagamento: Pagamento) -> None: ...


class Pagamentos(Repositorio[Pagamento], Protocol):
    async def da_compra(self, compra_id: str) -> Pagamento | None: ...
    async def pendentes_do_cpf(self, cpf: str) -> list[Pagamento]: ...


class Processados(Protocol):
    """Chaves de comandos já executados: a deduplicação do Carrinho."""
    async def existe(self, chave: str) -> bool: ...
    async def registrar(self, chave: str, expira_em: timedelta) -> None: ...


JANELA_DE_DEDUPLICACAO = timedelta(days=7)


# [livro:aprovar_pagamento]
class AprovarPagamento:
    """Cria o pagamento e pede a cobrança. Idempotente pela chave do comando, também no gateway."""

    # [omitir]
    def __init__(self, pagamentos: Pagamentos, gateway: GatewayDePagamento, eventos: Eventos,
                 processados: Processados):
        self.pagamentos, self.gateway, self.eventos, self.processados = pagamentos, gateway, eventos, processados

    # [/omitir]
    async def executar(self, compra_id: str, valor: int, chave: str, correlacao: str | None = None,
                       cpf: str | None = None, callback_do_gateway: str | None = None,
                       callback: str | None = None) -> Pagamento:
        if await self.processados.existe(chave):                       # repetido: não executa de novo
            return await self.pagamentos.da_compra(compra_id)          # o resultado já foi publicado
        pagamento = Pagamento.criar(compra_id, Dinheiro(valor), cpf=cpf, correlacao=correlacao, callback=callback)
        await self.pagamentos.salvar(pagamento)                        # pseudo-estado PENDENTE
        # o gateway também recebe a chave, para não cobrar duas vezes se a falha ocorrer depois da cobrança
        if callback_do_gateway:                                        # o resultado chega pelo webhook
            await self.gateway.cobrar(pagamento, callback_do_gateway, idempotency_key=chave)
        else:                                                          # espera o gateway
            resposta = await self.gateway.cobrar_agora(pagamento, idempotency_key=chave)
            pagamento = await RegistrarResultado(self.pagamentos, self.eventos).aplicar(pagamento, resposta)
        await self.processados.registrar(chave, expira_em=JANELA_DE_DEDUPLICACAO)   # janela de deduplicação
        return pagamento
# [/livro:aprovar_pagamento]


class RegistrarResultado:
    """Aplica a resposta do gateway (síncrona ou do webhook) e publica o resultado."""

    def __init__(self, pagamentos: Pagamentos, eventos: Eventos):
        self.pagamentos, self.eventos = pagamentos, eventos

    async def executar(self, pagamento_id: str, resposta: RespostaDoGateway) -> Pagamento:
        return await self.aplicar(await self.pagamentos.por_id(pagamento_id), resposta)

    async def aplicar(self, pagamento: Pagamento, resposta: RespostaDoGateway) -> Pagamento:
        evento = pagamento.registrar_resultado(resposta.autorizado, resposta.codigo_autorizacao, resposta.motivo)
        await self.pagamentos.salvar(pagamento)
        pagamento.retirar_eventos()
        await self.eventos.publicar(evento, pagamento.correlacao)       # aprovado (event) ou recusado (error)
        return pagamento


class EstornarPagamento:
    def __init__(self, pagamentos: Pagamentos, gateway: GatewayDePagamento, eventos: Eventos):
        self.pagamentos, self.gateway, self.eventos = pagamentos, gateway, eventos

    async def executar(self, compra_id: str, correlacao: str | None = None) -> Pagamento | None:
        pagamento = await self.pagamentos.da_compra(compra_id)
        if pagamento is None or pagamento.situacao.value == "ESTORNADO":   # nada a estornar, ou já estornado
            return pagamento
        evento = pagamento.estornar()
        await self.gateway.estornar(pagamento)
        await self.pagamentos.salvar(pagamento)
        pagamento.retirar_eventos()
        await self.eventos.publicar(evento, correlacao)
        return pagamento


class ReterPagamentosDoCpf:
    """Reação ao alerta de fraude: pagamentos pendentes do CPF ficam retidos para análise."""

    def __init__(self, pagamentos: Pagamentos):
        self.pagamentos = pagamentos

    async def executar(self, cpf: str) -> int:
        retidos = 0
        for pagamento in await self.pagamentos.pendentes_do_cpf(cpf):
            pagamento.reter()
            await self.pagamentos.salvar(pagamento)
            retidos += 1
        return retidos


__all__ = ["AprovarPagamento", "EstornarPagamento", "GatewayDePagamento", "GatewayIndisponivel", "Pagamentos", "Processados",
           "RegistrarResultado", "RegraDeNegocio", "ReterPagamentosDoCpf", "RespostaDoGateway"]
