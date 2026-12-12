"""Load Balancing nos exemplos do Nosso Cinema.

- PorDisponibilidade (availability-based): só as instâncias no ar e prontas entram na escolha.
- PorCarga (load-based): entre as disponíveis, a com menos requisições em andamento.
- PorPeso (weighted round robin): a versão nova como canary, com uma fração das requisições.
- AnelDeHash (consistent hashing): a mesma chave vai sempre à mesma instância.
"""
from __future__ import annotations

import bisect
import hashlib
import itertools
from collections import defaultdict

from comum.web import http


# [livro:availability_based]
class PorDisponibilidade:
    def __init__(self, principais: list[str], saude, reservas: list[str] = ()):
        self.principais, self.reservas, self.saude = principais, list(reservas), saude

    def disponiveis(self) -> list[str]:
        prontas = [i for i in self.principais if self.saude.pronta(i)]   # no ar e pronta
        return prontas or [i for i in self.reservas if self.saude.pronta(i)]
# [/livro:availability_based]


# [livro:load_based]
class PorCarga:
    def __init__(self, disponibilidade: "PorDisponibilidade"):
        self.disponibilidade = disponibilidade    # só compara as instâncias disponíveis
        self.em_andamento = defaultdict(int)

    def escolher(self) -> str:
        return min(self.disponibilidade.disponiveis(), key=lambda i: self.em_andamento[i])

    async def encaminhar(self, requisicao):
        instancia = self.escolher()
        self.em_andamento[instancia] += 1
        try:
            return await http.enviar(instancia, requisicao)
        finally:
            self.em_andamento[instancia] -= 1
# [/livro:load_based]


# [livro:weighted_round_robin]
class PorPeso:
    def __init__(self, pesos: dict[str, int]):
        self.pesos = pesos                        # {"compra-v1-a": 3, "compra-v1-b": 3, "compra-v1-c": 3, "compra-v2-d": 1}
        self.rodada = itertools.cycle(self._montar())

    def _montar(self) -> list[str]:
        return [i for i, peso in self.pesos.items() for _ in range(peso)]

    def escolher(self) -> str:
        return next(self.rodada)

    def ajustar(self, instancia: str, peso: int) -> None:
        self.pesos[instancia] = peso              # peso 0 tira o canary; peso maior amplia a liberação
        self.rodada = itertools.cycle(self._montar())
# [/livro:weighted_round_robin]


# [livro:consistent_hashing]
class AnelDeHash:
    def __init__(self, instancias: list[str], pontos_por_instancia: int = 100):
        self.anel = sorted((self._hash(f"{i}#{p}"), i)
                           for i in instancias for p in range(pontos_por_instancia))

    @staticmethod
    def _hash(valor: str) -> int:
        return int.from_bytes(hashlib.sha256(valor.encode()).digest()[:8], "big")

    def escolher(self, chave: str) -> str:
        posicao = bisect.bisect(self.anel, (self._hash(chave), ""))
        return self.anel[posicao % len(self.anel)][1]

# recomendacoes = AnelDeHash(["reco-a", "reco-b", "reco-c"])
# recomendacoes.escolher("cliente-42")   # sempre a mesma instância para o mesmo cliente
# [/livro:consistent_hashing]
