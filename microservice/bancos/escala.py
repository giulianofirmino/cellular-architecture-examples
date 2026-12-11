"""Database Scalability nos exemplos do Nosso Cinema: réplicas de leitura, sharding, multi-primary e cache."""
from __future__ import annotations

import asyncio
import bisect
import hashlib
import json
import time


# [livro:db_replicas]
class Conexoes:
    """Escritas no primário; leituras nas réplicas, exceto logo depois de uma escrita do mesmo cliente."""

    def __init__(self, primario, replicas, janela_segundos: float = 5.0):
        self.primario, self.replicas, self.janela = primario, replicas, janela_segundos
        self.ultima_escrita: dict[str, float] = {}

    def para_escrita(self, cliente_id: str):
        self.ultima_escrita[cliente_id] = time.monotonic()
        return self.primario

    def para_leitura(self, cliente_id: str):
        if time.monotonic() - self.ultima_escrita.get(cliente_id, 0) < self.janela:
            return self.primario                       # read-your-writes: a réplica pode estar atrasada
        return self.replicas[hash(cliente_id) % len(self.replicas)]
# [/livro:db_replicas]


# [livro:db_shard]
def shard_da_sessao(sessao_id: str, shards: list) -> object:
    """Os assentos e os ingressos de uma sessão ficam sempre no mesmo shard."""
    h = int(hashlib.sha256(sessao_id.encode()).hexdigest(), 16)
    return shards[h % len(shards)]
# [/livro:db_shard]


# [livro:db_multi_primario]
REGIAO_DO_CINEMA = {"paulista": "sudeste", "boa-viagem": "nordeste", "moinhos": "sul"}


class MultiPrimario:
    """Cada região tem um primário que aceita escritas, e os primários replicam entre si.

    Para evitar conflitos, cada compra tem uma região dona: a do cinema da sessão. Ela é gravada sempre
    no primário dessa região, e as outras regiões só a leem pela replicação.
    """

    def __init__(self, primarios: dict[str, object], regiao_local: str):
        self.primarios, self.regiao_local = primarios, regiao_local

    def para_escrita(self, cinema: str):
        return self.primarios[REGIAO_DO_CINEMA[cinema]]     # o dono da linha decide onde ela é gravada

    def para_leitura(self):
        return self.primarios[self.regiao_local]             # a leitura usa o primário mais próximo
# [/livro:db_multi_primario]


# [livro:db_cache]
async def programacao_do_dia(cache, banco, cidade: str, data: str) -> list[dict]:
    """Cache-Aside: procura no cache; se não encontra, lê do banco e guarda por cinco minutos."""
    chave = f"programacao:{cidade}:{data}"
    if (em_cache := await cache.get(chave)) is not None:
        return json.loads(em_cache)
    sessoes = await banco.sessoes_do_dia(cidade, data)
    await cache.set(chave, json.dumps(sessoes), ex=300)
    return sessoes
# [/livro:db_cache]


class QuorumNaoAtingido(Exception):
    pass


# [livro:db_leaderless]
class Quorum:
    """Leaderless: grava e lê em várias réplicas, sem primário; com W + R > N, a leitura vê a última escrita."""

    def __init__(self, replicas: list, w: int = 2, r: int = 2):
        self.replicas, self.w, self.r = replicas, w, r          # N = len(replicas), por exemplo 3

    async def gravar(self, chave: str, valor: dict) -> None:
        versao = time.time_ns()                                  # a versão mais nova vence na leitura
        feitas = await asyncio.gather(*(rep.gravar(chave, valor, versao) for rep in self.replicas),
                                      return_exceptions=True)
        if sum(not isinstance(f, Exception) for f in feitas) < self.w:
            raise QuorumNaoAtingido(chave)                       # uma réplica fora do ar não impede a escrita

    async def ler(self, chave: str) -> dict:
        lidas = await asyncio.gather(*(rep.ler(chave) for rep in self.replicas), return_exceptions=True)
        validas = [l for l in lidas if not isinstance(l, Exception)]
        if len(validas) < self.r:
            raise QuorumNaoAtingido(chave)
        return max(validas, key=lambda l: l["versao"])["valor"]
# [/livro:db_leaderless]


def _hash(texto: str) -> int:
    return int(hashlib.sha256(texto.encode()).hexdigest()[:16], 16)


# [livro:db_hash_consistente]
class AnelDeShards:
    """Consistent hashing: cada shard ocupa vários pontos de um anel, e a chave vai ao primeiro ponto à frente.

    Com hash % N, um shard novo muda o destino de quase todas as chaves; no anel, só as chaves
    que caem nos pontos do shard novo mudam de lugar.
    """

    def __init__(self, shards: list[str], pontos_por_shard: int = 100):
        self.anel = sorted((_hash(f"{s}#{i}"), s) for s in shards for i in range(pontos_por_shard))
        self.posicoes = [p for p, _ in self.anel]

    def shard_da_sessao(self, sessao_id: str) -> str:
        i = bisect.bisect(self.posicoes, _hash(sessao_id)) % len(self.anel)
        return self.anel[i][1]
# [/livro:db_hash_consistente]
