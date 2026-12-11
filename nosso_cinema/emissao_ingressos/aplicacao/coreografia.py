"""Casos de uso da Emissão de Ingressos para a coreografia (Event-Driven e Signal-Driven).

Sem orquestração, a Emissão reage ao PagamentoAprovado, que só diz qual compra foi paga. Os
assentos e a sessão ela já conhece: guardou-os ao receber os AssentosReservados da Compra, numa
cópia local (Database per Service: em vez de perguntar à Compra, ouve os seus eventos).
"""
from __future__ import annotations

from typing import Protocol

from . import CancelarIngressos, EmitirIngressos


class Reservas(Protocol):
    async def guardar(self, compra_id: str, sessao_id: str, assentos: list[str]) -> None: ...
    async def da_compra(self, compra_id: str) -> dict | None: ...


class ReservaDesconhecida(Exception):
    """Falha técnica: o PagamentoAprovado chegou antes dos AssentosReservados. Vai para o DLS e volta depois."""
    temporaria = True


class GuardarReserva:
    def __init__(self, reservas: Reservas):
        self.reservas = reservas

    async def executar(self, compra_id: str, sessao_id: str, assentos: list[str]) -> None:
        await self.reservas.guardar(compra_id, sessao_id, assentos)


class EmitirAposPagamento:
    def __init__(self, reservas: Reservas, emitir: EmitirIngressos):
        self.reservas, self.emitir = reservas, emitir

    async def executar(self, compra_id: str, correlacao: str | None = None) -> list[str]:
        reserva = await self.reservas.da_compra(compra_id)
        if reserva is None:
            raise ReservaDesconhecida(compra_id)
        return await self.emitir.executar(compra_id, reserva["sessaoId"], reserva["assentos"], correlacao)


class Bloqueios(Protocol):
    async def adicionar(self, cpf: str, valido_ate: str) -> None: ...


class SuspenderEmissoesDoCpf:
    """Reação ao alerta de fraude: a emissão para esse CPF fica suspensa até a data informada."""

    def __init__(self, bloqueios: Bloqueios):
        self.bloqueios = bloqueios

    async def executar(self, cpf: str, valido_ate: str) -> None:
        await self.bloqueios.adicionar(cpf, valido_ate)


class CancelarAposEstorno:
    def __init__(self, cancelar: CancelarIngressos):
        self.cancelar = cancelar

    async def executar(self, compra_id: str, correlacao: str | None = None) -> int:
        return await self.cancelar.executar(compra_id, correlacao)
