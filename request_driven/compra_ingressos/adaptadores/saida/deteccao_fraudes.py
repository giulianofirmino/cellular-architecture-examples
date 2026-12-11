"""Saída da Compra de Ingressos para a Detecção de Fraudes, protegida por bulkhead e circuit breaker."""
from __future__ import annotations

import os

from comum.resiliencia import Bulkhead, CircuitBreaker
from comum.web import http

DETECCAO_FRAUDES = os.environ.get("DETECCAO_FRAUDES", "http://deteccao-fraudes.nossocinema.internal")


class DeteccaoFraudesHttp:
    # [livro:45]
    def __init__(self):
        self.limite = Bulkhead(20, "DeteccaoFraudes")    # chamadas simultâneas que a Detecção de Fraudes suporta daqui
        self.disjuntor = CircuitBreaker(self._analisar, volume_minimo=20, limite_de_falhas=0.5, reabrir_apos=30,
                                        fallback=lambda pedido: {"decisao": "REVISAO_MANUAL"})

    async def analisar(self, compra_id: str, valor: int) -> dict:
        return await self.limite.chamar(lambda: self.disjuntor.chamar(
            {"compraId": compra_id, "valor": valor}))     # com timeout e circuit breaker
    # [/livro:45]

    async def _analisar(self, pedido):
        return (await http.post(f"{DETECCAO_FRAUDES}/analises", json=pedido, timeout=0.8)).json()
