"""Padrões de resiliência dos exemplos: Circuit Breaker, DataLoader, Retry, Bulkhead, prazo e hedged request.

Ficam fora das camadas de cada aplicação porque são técnicos: os adaptadores os usam ao chamar
outros serviços, e o modelo e os casos de uso nem sabem que existem.
"""
from __future__ import annotations

import asyncio
import random
import time
from typing import Any, Awaitable, Callable


class CircuitBreaker:
    """Fechado → aberto ao passar do limite de falhas → meio aberto depois de `reabrir_apos` segundos."""

    def __init__(self, chamar: Callable[[Any], Awaitable[Any]], volume_minimo=20, limite_de_falhas=0.5,
                 reabrir_apos=30.0, fallback=None, ao_abrir=None, ao_fechar=None):
        self._chamar, self._fallback = chamar, fallback
        self._volume, self._limite, self._reabrir = volume_minimo, limite_de_falhas, reabrir_apos
        self._ao_abrir, self._ao_fechar = ao_abrir or (lambda: None), ao_fechar or (lambda: None)
        self._chamadas = self._falhas = 0
        self._aberto_em: float | None = None

    async def chamar(self, pedido):
        if self._aberto_em is not None and time.monotonic() - self._aberto_em < self._reabrir:
            return await self._recorrer(pedido)
        try:
            resultado = await self._chamar(pedido)
        except Exception:
            self._registrar(falhou=True)
            return await self._recorrer(pedido)
        self._registrar(falhou=False)
        return resultado

    async def _recorrer(self, pedido):
        if self._fallback is None:
            raise RuntimeError("circuito aberto")
        r = self._fallback(pedido)
        return await r if asyncio.iscoroutine(r) else r

    def _registrar(self, falhou: bool):
        if self._aberto_em is not None:                 # meio aberto: uma chamada decide
            if falhou:
                self._aberto_em = time.monotonic()
            else:
                self._aberto_em, self._chamadas, self._falhas = None, 0, 0
                self._ao_fechar()
            return
        self._chamadas += 1
        self._falhas += falhou
        if self._chamadas >= self._volume and self._falhas / self._chamadas >= self._limite:
            self._aberto_em = time.monotonic()
            self._ao_abrir()


class DataLoader:
    """Agrupa as chamadas `load(id)` feitas no mesmo ciclo em uma única busca em lote."""

    def __init__(self, buscar_lote: Callable[[list], Awaitable[list]]):
        self._buscar, self._fila, self._agendado = buscar_lote, [], False

    async def load(self, chave):
        futuro = asyncio.get_running_loop().create_future()
        self._fila.append((chave, futuro))
        if not self._agendado:
            self._agendado = True
            asyncio.get_running_loop().call_soon(lambda: asyncio.ensure_future(self._despachar()))
        return await futuro

    async def _despachar(self):
        fila, self._fila, self._agendado = self._fila, [], False
        valores = await self._buscar([c for c, _ in fila])
        for (_, futuro), valor in zip(fila, valores):
            futuro.set_result(valor)


# [livro:39]
TEMPORARIOS = {"UNAVAILABLE", "DEADLINE_EXCEEDED", "RESOURCE_EXHAUSTED"}   # gRPC; em HTTP: 502, 503, 504


def temporario(erro: Exception) -> bool:
    codigo = getattr(erro, "code", None)
    codigo = codigo() if callable(codigo) else codigo
    return getattr(codigo, "name", codigo) in TEMPORARIOS or getattr(erro, "status", None) in (502, 503, 504)


async def com_retry(chamar, tentativas=3, base=0.2):
    """Repete só erros temporários, com backoff exponencial e jitter; nunca recusas de negócio."""
    for n in range(1, tentativas + 1):
        try:
            return await chamar()
        except Exception as erro:
            if not temporario(erro) or n == tentativas:
                raise
            await asyncio.sleep(base * 2 ** (n - 1) * (0.5 + random.random()))   # 200, 400, 800 ms, com jitter
# [/livro:39]


class Sobrecarga(Exception):
    """O limite de chamadas simultâneas foi atingido (bulkhead)."""


# [livro:45]
class Bulkhead:
    """Limita as chamadas simultâneas a uma dependência e rejeita o excedente na hora, sem fila."""

    def __init__(self, limite: int, nome: str):
        self.limite, self.nome, self.em_uso = limite, nome, 0

    async def chamar(self, chamar):
        if self.em_uso >= self.limite:
            raise Sobrecarga(f"{self.nome} no limite")          # falha rápida
        self.em_uso += 1
        try:
            return await chamar()
        finally:
            self.em_uso -= 1
# [/livro:45]


# [livro:46]
async def com_prazo(chamada, segundos):
    return await asyncio.wait_for(chamada, segundos)


async def com_reserva(chamar, apos):
    """Hedged request: se a primeira chamada demorar, envia outra e usa a que responder primeiro."""
    primeira = asyncio.ensure_future(chamar())
    feitas, _ = await asyncio.wait({primeira}, timeout=apos)
    if feitas:
        return primeira.result()
    reserva = asyncio.ensure_future(chamar())
    feitas, pendentes = await asyncio.wait({primeira, reserva}, return_when=asyncio.FIRST_COMPLETED)
    for p in pendentes:
        p.cancel()
    return feitas.pop().result()
# [/livro:46]
