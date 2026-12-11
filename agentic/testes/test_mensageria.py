"""Testa a Execucao com um agente falso, que pausa como o LangGraph (sem o framework instalado).

    python agentic/testes/test_mensageria.py      (a partir da pasta exemplos)
"""
import asyncio
import pathlib
import sys
from types import SimpleNamespace

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))

import agentic.mensageria as m  # noqa: E402


class AgenteFalso:
    """Pede TrocarSessao na primeira chamada e responde quando recebe o resultado."""
    def __init__(self):
        self.estado = {}

    async def ainvoke(self, entrada, config):
        conversa = config["configurable"]["thread_id"]
        if isinstance(entrada, dict):
            self.estado[conversa] = "esperando"
            return {"__interrupt__": [SimpleNamespace(id="p1", value={"acao": "TrocarSessao", "entrada": {"compraId": "c1"}})]}
        resultado = entrada.resume["p1"]
        return {"messages": [SimpleNamespace(content=f"Pronto: {resultado['tipo']}")]}


class ComandoFalso:
    def __init__(self, resume=None):
        self.resume = resume


async def principal():
    m.Command = ComandoFalso
    enviados = []
    async def enviar(acao, entrada, correlacao):
        enviados.append((acao, entrada, correlacao))
    execucao = m.Execucao(AgenteFalso(), enviar)
    assert await execucao.iniciar("conv-1", "Quero trocar a sessão") is None
    assert enviados == [("TrocarSessao", {"compraId": "c1"}, "conv-1:p1")]
    print("  ok · a ferramenta pausa o agente, e a ação sai como mensagem com a conversa e a pausa na correlação")
    texto = await execucao.retomar("conv-1:p1", {"tipo": "SessaoTrocada"})
    assert texto == "Pronto: SessaoTrocada"
    print("  ok · o resultado retoma a mesma conversa, e o agente termina a resposta")


asyncio.run(principal())
print("todos os testes passaram")


async def consumidor():
    from agentic.adaptacao.base import ConsumidorDoAgente

    class AgenteComEstado(AgenteFalso):
        async def aget_state(self, config):
            pausado = self.estado.get(config["configurable"]["thread_id"]) == "esperando"
            return SimpleNamespace(interrupts=[SimpleNamespace(id="p1")] if pausado else [])

        async def ainvoke(self, entrada, config):
            r = await super().ainvoke(entrada, config)
            if not isinstance(entrada, dict):
                self.estado[config["configurable"]["thread_id"]] = "fim"
            return r

    class Saida:
        def __init__(self):
            self.acoes, self.respostas, self.prazos = [], [], []
        async def acao(self, nome, entrada, correlacao): self.acoes.append((nome, correlacao))
        async def resposta(self, conversa, texto): self.respostas.append((conversa, texto))
        async def prazo(self, correlacao, segundos): self.prazos.append(correlacao)

    class Vistas:
        def __init__(self): self.ids = set()
        async def primeira_vez(self, i):
            novo = i not in self.ids; self.ids.add(i); return novo

    saida = Saida()
    c = ConsumidorDoAgente(m.Execucao(AgenteComEstado(), None), saida, Vistas())
    pergunta = {"id": "m1", "kind": "question", "type": "PerguntaAtendimentoCliente", "correlationid": "conv-2",
                "data": {"texto": "Quero trocar"}}
    await c.receber(pergunta)
    await c.receber(pergunta)
    assert saida.acoes == [("TrocarSessao", "conv-2:p1")] and saida.prazos == ["conv-2:p1"]
    print("  ok · a pergunta inicia o agente, a ação sai pela Saída com um prazo, e a reentrega é ignorada")
    await c.receber({"id": "m2", "kind": "event", "type": "SessaoTrocada", "correlationid": "conv-2:p1", "data": {}})
    assert saida.respostas == [("conv-2", "Pronto: SessaoTrocada")]
    await c.receber({"id": "m3", "kind": "event", "type": "PrazoEsgotado", "correlationid": "conv-2:p1", "data": {}})
    assert len(saida.respostas) == 1
    print("  ok · o resultado retoma e responde; o prazo que chega depois de uma pausa encerrada é descartado")


asyncio.run(consumidor())
print("consumidor: todos os testes passaram")
