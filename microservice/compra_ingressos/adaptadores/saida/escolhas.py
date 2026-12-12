"""Horizontal Scaling: a escolha dos assentos sai da memória da instância e vai para o Redis.

Com a escolha no Redis, a Compra de Ingressos fica stateless: a confirmação pode cair em
qualquer instância e encontra os assentos escolhidos.
"""
from __future__ import annotations

import json


# [livro:horizontal_scaling]
class EscolhasNoRedis:
    def __init__(self, redis, expira_em: int = 600):
        self.redis, self.expira_em = redis, expira_em

    async def guardar(self, compra_id: str, assentos: list[str]) -> None:
        await self.redis.set(f"escolha:{compra_id}", json.dumps(assentos), ex=self.expira_em)

    async def buscar(self, compra_id: str) -> list[str]:
        valor = await self.redis.get(f"escolha:{compra_id}")
        return json.loads(valor) if valor else []
# [/livro:horizontal_scaling]
