from __future__ import annotations

import os
from typing import Protocol

LIMIT = float(os.environ.get("RISK_LIMIT", "0.8"))


class Model(Protocol):
    version: str
    def predict(self, features: dict) -> float: ...


class Features(Protocol):
    async def de(self, cpf: str) -> dict: ...


class Predictions(Protocol):
    async def record(self, cpf: str, version: str, features: dict, score: float) -> None: ...


# [book:risk]
class EvaluateRisk:
    # [omit]
    def __init__(self, model: Model, features: Features, predictions: Predictions):
        self.model, self.features, self.predictions = model, features, predictions

    # [/omit]
    async def execute(self, cpf: str) -> float:
        current = await self.features.de(cpf)
        score = self.model.predict(current)
        await self.predictions.record(cpf, self.model.version, current, score)
        return score

    @staticmethod
    def suspect(score: float) -> bool:
        return score > LIMIT
# [/book:risk]
