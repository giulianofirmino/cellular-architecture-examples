"""Rate Limiting e Throttling no mapa da sessão.

O token bucket fica no Redis, comum a todas as instâncias: na memória de cada uma, o serviço
voltaria a ser stateful, e o limite valeria por instância, e não por cliente.
"""
from __future__ import annotations

import math
import time

from comum.web import app, json, resposta


# [livro:rate_limiting]
class TokenBucket:
    def __init__(self, redis, taxa: float, maximo: int):
        self.redis, self.taxa, self.maximo = redis, taxa, maximo

    async def permitir(self, cliente: str) -> tuple[bool, float]:
        # em produção, a leitura e a gravação vão juntas em um script atômico do Redis
        agora = time.time()
        fichas, ultimo = await self.redis.hmget(f"balde:{cliente}", "fichas", "ultimo")
        fichas = float(fichas) if fichas else self.maximo
        fichas = min(self.maximo, fichas + (agora - float(ultimo or agora)) * self.taxa)
        permitido = fichas >= 1
        await self.redis.hset(f"balde:{cliente}", mapping={"fichas": fichas - permitido, "ultimo": agora})
        return permitido, 0 if permitido else (1 - fichas) / self.taxa
# [/livro:rate_limiting]


def rotas(redis, mapa_da_sessao, uso_da_capacidade):
    # [livro:rate_limiting]
    limite = TokenBucket(redis, taxa=5, maximo=10)          # 5 por segundo, rajadas de até 10

    @app.get("/sessoes/{id}/mapa")
    async def mapa(req):
        if uso_da_capacidade() > 0.8:                         # throttling: o mapa cede lugar às compras
            return resposta(503, headers={"Retry-After": "2"})
        permitido, espera = await limite.permitir(req.cliente_id)
        if not permitido:                                    # rate limiting: o cliente passou do limite
            return resposta(429, headers={"Retry-After": str(math.ceil(espera))})
        return json(await mapa_da_sessao.executar(req.params["id"]))
    # [/livro:rate_limiting]
