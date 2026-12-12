"""Testa os padrões de Scalability de Microservice Architecture, em memória (sem Redis nem Kubernetes).

    python microservice/testes/test_escala.py      (a partir da pasta exemplos)
"""
import asyncio
import pathlib
import sys
from collections import Counter

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ)]

from microservice.compra_ingressos.adaptadores.saida.escolhas import EscolhasNoRedis  # noqa: E402
from microservice.escala.balanceador import AnelDeHash, PorCarga, PorDisponibilidade, PorPeso  # noqa: E402
from microservice.escala.limites import TokenBucket  # noqa: E402
from microservice.escala.regioes import PorRegiao  # noqa: E402


def conferir(condicao, mensagem):
    if not condicao:
        raise AssertionError(mensagem)
    print("  ok ·", mensagem)


class RedisEmMemoria:
    def __init__(self):
        self.valores, self.hashes = {}, {}

    async def set(self, chave, valor, ex=None):
        self.valores[chave] = valor

    async def get(self, chave):
        return self.valores.get(chave)

    async def hmget(self, chave, *campos):
        h = self.hashes.get(chave, {})
        return [h.get(c) for c in campos]

    async def hset(self, chave, mapping):
        self.hashes.setdefault(chave, {}).update(mapping)


class Saude:
    def __init__(self, no_ar):
        self.no_ar_ = set(no_ar)

    def pronta(self, instancia):
        return instancia in self.no_ar_

    def no_ar(self, regiao):
        return regiao in self.no_ar_


async def horizontal_scaling():
    redis = RedisEmMemoria()
    await EscolhasNoRedis(redis).guardar("91", ["F7", "F8"])          # instância A
    conferir(await EscolhasNoRedis(redis).buscar("91") == ["F7", "F8"],  # instância B
             "Horizontal Scaling: outra instância encontra a escolha no Redis")


def load_balancing():
    d = PorDisponibilidade(["a", "b", "c"], Saude({"a"}))
    conferir(d.disponiveis() == ["a"], "Availability-Based: só a instância no ar e pronta entra na escolha")
    d = PorDisponibilidade(["a", "b"], Saude({"r"}), reservas=["r"])
    conferir(d.disponiveis() == ["r"], "Availability-Based: a reserva só entra quando as principais caem")

    carga = PorCarga(PorDisponibilidade(["a", "b"], Saude({"a", "b"})))
    carga.em_andamento["a"] = 1                                        # a A está presa no PIX
    conferir([carga.escolher() for _ in range(5)] == ["b"] * 5,
             "Load-Based: com a A ocupada, as consultas vão para a B")

    peso = PorPeso({"v1-a": 3, "v1-b": 3, "v1-c": 3, "v2-d": 1})
    conta = Counter(peso.escolher() for _ in range(100))
    conferir(conta["v2-d"] == 10, "Weighted Round Robin: o canary recebe 10% das requisições")
    peso.ajustar("v2-d", 0)
    conferir("v2-d" not in {peso.escolher() for _ in range(90)}, "Weighted Round Robin: peso 0 tira o canary")

    duas, tres = AnelDeHash(["A", "B"]), AnelDeHash(["A", "B", "C"])
    clientes = [f"cliente-{i}" for i in range(1000)]
    conferir(all(duas.escolher(c) == duas.escolher(c) for c in clientes),
             "Consistent Hashing: o mesmo cliente vai sempre à mesma instância")
    movidos = sum(duas.escolher(c) != tres.escolher(c) for c in clientes) / len(clientes)
    conferir(movidos < 0.45, f"Consistent Hashing: ao entrar a C, só {movidos:.0%} dos clientes mudam de dono")

    regioes = PorRegiao(lambda ip: "nordeste", Saude({"sul", "sudeste"}))
    conferir(regioes.escolher("200.1.2.3") == "sudeste", "Geolocation Routing: com o nordeste fora, Recife vai ao sudeste")


async def rate_limiting():
    limite = TokenBucket(RedisEmMemoria(), taxa=5, maximo=10)
    respostas = [(await limite.permitir("cliente-42"))[0] for _ in range(12)]
    conferir(respostas.count(True) == 10, "Rate Limiting: a rajada passa até 10 e o resto é recusado")


if __name__ == "__main__":
    print("Scalability em Microservice Architecture")
    asyncio.run(horizontal_scaling())
    load_balancing()
    asyncio.run(rate_limiting())
