"""Caso de uso da Inference Cell (Detecção de Fraudes): o risco de uma compra, igual em todos os estilos.

O modelo cognitivo (um classificador treinado), as features e o histórico de predições ficam atrás das portas.
"""
from __future__ import annotations

import os
from typing import Protocol

LIMITE = float(os.environ.get("LIMITE_RISCO", "0.8"))      # score a partir do qual a compra é suspeita


class Modelo(Protocol):
    versao: str
    def prever(self, features: dict) -> float: ...


class Features(Protocol):
    async def de(self, cpf: str) -> dict: ...


class Predicoes(Protocol):
    async def registrar(self, cpf: str, versao: str, features: dict, score: float) -> None: ...


# [livro:risco]
class AvaliarRisco:
    # [omitir]
    def __init__(self, modelo: Modelo, features: Features, predicoes: Predicoes):
        self.modelo, self.features, self.predicoes = modelo, features, predicoes

    # [/omitir]
    async def executar(self, cpf: str) -> float:
        atuais = await self.features.de(cpf)
        score = self.modelo.prever(atuais)
        # o histórico de predições alimenta o monitoramento de desvio e o próximo treino
        await self.predicoes.registrar(cpf, self.modelo.versao, atuais, score)
        return score

    @staticmethod
    def suspeito(score: float) -> bool:
        return score > LIMITE
# [/livro:risco]
