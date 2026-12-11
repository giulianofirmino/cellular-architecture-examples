"""Chave-valor no Redis: o bloqueio temporário de um assento enquanto o cliente paga."""
from __future__ import annotations

try:
    from redis.asyncio import Redis
except ImportError:                                # pip install redis
    Redis = None

BLOQUEIO_SEGUNDOS = 600                            # dez minutos para concluir o pagamento


# [livro:db_bloqueio]
async def bloquear(redis: Redis, sessao_id: str, assento: str, compra_id: str) -> bool:
    """Só o primeiro consegue: NX grava apenas se a chave não existir, e EX a faz expirar sozinha."""
    return bool(await redis.set(f"bloqueio:{sessao_id}:{assento}", compra_id, nx=True, ex=BLOQUEIO_SEGUNDOS))


async def liberar(redis: Redis, sessao_id: str, assento: str) -> None:
    await redis.delete(f"bloqueio:{sessao_id}:{assento}")
# [/livro:db_bloqueio]
