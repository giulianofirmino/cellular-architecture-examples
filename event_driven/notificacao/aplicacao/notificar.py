"""Caso de uso da Notificação: avisar o cliente. É uma aplicação de entrega, sem estado próprio."""
from __future__ import annotations

from typing import Protocol


class Canais(Protocol):
    async def enviar(self, cliente_id: str, modelo: str, dados: dict) -> None: ...   # e-mail, push...


class NotificarCompraConfirmada:
    def __init__(self, canais: Canais):
        self.canais = canais

    async def executar(self, cliente_id: str, compra_id: str) -> None:
        await self.canais.enviar(cliente_id, "CompraConfirmada", {"compraId": compra_id})
