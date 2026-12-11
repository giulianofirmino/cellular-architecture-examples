"""Caso de uso da Notification Cell para interfaces de usuário: avisar a tela de uma compra."""
from __future__ import annotations

from typing import Protocol


class Telas(Protocol):
    def enviar(self, compra_id: str, dados: dict) -> None: ...


class Avisar:
    def __init__(self, telas: Telas):
        self.telas = telas

    async def executar(self, compra_id: str, dados: dict) -> None:
        self.telas.enviar(compra_id, dados)              # se a tela não estiver aberta, não há o que fazer
