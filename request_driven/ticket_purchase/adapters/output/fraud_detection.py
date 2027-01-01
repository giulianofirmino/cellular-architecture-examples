from __future__ import annotations

import os

from common.resilience import Bulkhead, CircuitBreaker
from common.web import http

FRAUD_DETECTION = os.environ.get("FRAUD_DETECTION", "http://fraud-detection.ourcinema.internal")


class HttpFraudDetection:
    # [book:45]
    def __init__(self):
        self.limit = Bulkhead(20, "FraudDetection")
        self.circuit_breaker = CircuitBreaker(self._analyze, volume_min=20, failure_limit=0.5, reopen_after=30,
                                        fallback=lambda request: {"decision": "REVIEW_MANUAL"})

    async def analyze(self, purchase_id: str, amount: int) -> dict:
        return await self.limit.call(lambda: self.circuit_breaker.call(
            {"purchaseId": purchase_id, "amount": amount}))
    # [/book:45]

    async def _analyze(self, request):
        return (await http.post(f"{FRAUD_DETECTION}/analyses", json=request, timeout=0.8)).json()
