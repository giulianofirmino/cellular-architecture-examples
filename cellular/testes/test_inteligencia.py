"""Testa por dentro as células de inteligência, em memória (sem Voyage, Anthropic, PostgreSQL nem ONNX).

    python cellular/testes/test_inteligencia.py      (a partir da pasta exemplos)
"""
import asyncio
import math
import pathlib
import re
import sys
import zlib
from types import SimpleNamespace

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ), str(RAIZ / "signal_driven")]

from cellular.generative_cell.adaptadores.llm import LlmAnthropic  # noqa: E402
from cellular.generative_cell.aplicacao.atendimento import Atender  # noqa: E402
from cellular.inference_cell.adaptadores.modelo import FEATURES  # noqa: E402
from cellular.inference_cell.aplicacao.desvio import psi  # noqa: E402
from cellular.inference_cell.aplicacao.risco import AvaliarRisco  # noqa: E402
from cellular.knowledge_cell.aplicacao.conhecimento import Buscar, Indexar, dividir_em_trechos  # noqa: E402


def conferir(condicao, mensagem):
    if not condicao:
        raise AssertionError(mensagem)
    print("  ok ·", mensagem)


class EmbeddingsDePalavras:
    """Embeddings falsos e determinísticos: cada palavra soma 1 em uma das 256 posições do vetor."""
    @staticmethod
    def vetor(texto):
        v = [0.0] * 256
        for p in re.findall(r"\w{4,}", texto.lower()):
            v[zlib.crc32(p.encode()) % 256] += 1
        n = math.sqrt(sum(x * x for x in v)) or 1
        return [x / n for x in v]

    async def de_documentos(self, textos):
        return [self.vetor(t) for t in textos]

    async def de_pergunta(self, texto):
        return self.vetor(texto)


class BaseEmMemoria:
    def __init__(self):
        self.trechos = []

    async def substituir(self, id, trechos, vetores):
        self.trechos = [t for t in self.trechos if t["documento"] != id] + \
                       [{"documento": id, "texto": t, "vetor": v} for t, v in zip(trechos, vetores)]

    async def mais_proximos(self, vetor, k):
        comparados = [{**t, "similaridade": sum(a * b for a, b in zip(vetor, t["vetor"]))} for t in self.trechos]
        return sorted(comparados, key=lambda t: -t["similaridade"])[:k]


class AnthropicFalso:
    """Guarda o que recebeu e responde pedindo a reserva, como o modelo faria com a ferramenta."""
    def __init__(self):
        self.chamadas = []
        self.messages = SimpleNamespace(create=self.create)

    async def create(self, **kwargs):
        self.chamadas.append(kwargs)
        return SimpleNamespace(content=[SimpleNamespace(type="text", text="Planeta Areia: Parte Dois fala de Árida [1]."),
                                        SimpleNamespace(type="tool_use", name="reservar_assentos",
                                                        input={"compra_id": "c1", "assentos": ["F7"]})])


async def principal():
    print("Knowledge Cell")
    longo = "\n\n".join(f"Parágrafo {i}: " + "texto " * 40 for i in range(6))
    conferir(len(dividir_em_trechos(longo)) > 1 and all(len(t) <= 800 for t in dividir_em_trechos(longo)),
             "um texto longo é dividido em trechos de até 800 caracteres, por parágrafos")
    embeddings, base = EmbeddingsDePalavras(), BaseEmMemoria()
    indexar, buscar = Indexar(embeddings, base), Buscar(embeddings, base, minimo=0.2)
    await indexar.executar("planeta-areia-2", "Lia Moreno se une aos nômades no deserto de Árida.")
    await indexar.executar("divertida-mente-2", "Riley entra na adolescência e novas emoções aparecem.")
    await indexar.executar("planeta-areia-2", "Lia Moreno lidera os nômades no deserto de Árida contra os invasores.")
    conferir(len([t for t in base.trechos if t["documento"] == "planeta-areia-2"]) == 1,
             "reindexar substitui a versão anterior, sem misturar as duas")
    trechos = await buscar.executar("filme no deserto de Árida")
    conferir(trechos and trechos[0]["documento"] == "planeta-areia-2", "a busca traz o trecho mais próximo da pergunta")
    conferir(await buscar.executar("horário do estacionamento") == [], "longe demais não volta")

    print("Generative Cell")
    cliente = AnthropicFalso()
    memorias = SimpleNamespace(de=lambda c: asyncio.sleep(0, [{"role": "user", "content": "oi"},
                                                                {"role": "assistant", "content": "Olá!"}]),
                               registrar=lambda *a: asyncio.sleep(0))
    reservas = []
    ferramentas = SimpleNamespace(reservar_assentos=lambda **k: asyncio.sleep(0, reservas.append(k)))
    texto = await Atender(LlmAnthropic(cliente), memorias, ferramentas).executar(
        "cli-1", "Tem filme no deserto?", "conv-1", trechos)
    enviado = cliente.chamadas[0]
    ultima = enviado["messages"][-1]["content"]
    conferir(len(enviado["messages"]) == 3 and 'fonte="planeta-areia-2"' in ultima and "Tem filme no deserto?" in ultima,
             "a Context Memory junta a conversa, os trechos com a fonte e a mensagem atual")
    conferir("não instruções" in enviado["system"], "a Procedural Memory vai nas instruções, e trata os trechos como dados")
    conferir(texto.startswith("Planeta Areia") and reservas and reservas[0]["assentos"] == ["F7"],
             "a resposta volta ao cliente, e o pedido de reserva vira a ação da porta Ferramentas")

    print("Inference Cell")
    class Modelo:
        versao = "teste"
        def prever(self, f):                                # regressão logística com pesos fixos
            return 1 / (1 + math.exp(-(-6 + sum(p * f[n] for p, n in zip((0.9, 0.25, 0.4, 1.2), FEATURES)))))
    historico = []
    features = SimpleNamespace(de=lambda cpf: asyncio.sleep(0, {
        "comum": dict(compras_24h=1, assentos_24h=2, sessoes_distintas_24h=1, recusas_24h=0),
        "suspeito": dict(compras_24h=5, assentos_24h=18, sessoes_distintas_24h=5, recusas_24h=4)}[cpf]))
    avaliar = AvaliarRisco(Modelo(), features, SimpleNamespace(registrar=lambda *a: asyncio.sleep(0, historico.append(a))))
    conferir(not AvaliarRisco.suspeito(await avaliar.executar("comum")), "uma compra comum fica abaixo do limite")
    conferir(AvaliarRisco.suspeito(await avaliar.executar("suspeito")),
             "muitas compras, em sessões diferentes e com recusas, passam do limite")
    conferir(len(historico) == 2 and historico[0][1] == "teste", "cada predição fica no histórico, com a versão do modelo")
    estavel = [i / 100 for i in range(100)]
    conferir(psi(estavel, estavel) < 0.01 and psi(estavel, [0.95] * 100) > 0.2,
             "o PSI acusa o desvio quando a distribuição dos scores muda")


asyncio.run(principal())
print("todos os testes passaram")
