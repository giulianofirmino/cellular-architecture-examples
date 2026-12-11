"""Adaptadores em memória das portas comuns: para testes e para rodar um contexto sem infraestrutura."""
from __future__ import annotations

import copy

from .modelo import EventoDeDominio
from .portas import ConflitoDeVersao


class RepositorioEmMemoria:
    def __init__(self):
        self.dados: dict[str, object] = {}

    async def por_id(self, id: str):
        a = self.dados.get(id)
        return copy.deepcopy(a) if a is not None else None

    async def salvar(self, agregado) -> None:
        atual = self.dados.get(agregado.id)
        if atual is not None and atual.versao != agregado.versao:
            raise ConflitoDeVersao(agregado.id)
        agregado.versao += 1
        guardado = copy.deepcopy(agregado)
        if hasattr(guardado, "_eventos"):
            guardado._eventos = []                         # o que se guarda é o estado, não os eventos pendentes
        self.dados[agregado.id] = guardado

    def todos(self) -> list:
        return [copy.deepcopy(a) for a in self.dados.values()]


class EventosEmMemoria:
    def __init__(self):
        self.publicados: list[tuple[EventoDeDominio, str | None]] = []

    async def publicar(self, evento: EventoDeDominio, correlacao: str | None = None) -> None:
        self.publicados.append((evento, correlacao))

    def tipos(self) -> list[str]:
        return [e.tipo for e, _ in self.publicados]


class ComandosEmMemoria:
    def __init__(self):
        self.enviados: list[tuple[str, str, dict, str | None]] = []

    async def enviar(self, destino: str, tipo: str, dados: dict, correlacao: str | None = None) -> None:
        self.enviados.append((destino, tipo, dados, correlacao))
