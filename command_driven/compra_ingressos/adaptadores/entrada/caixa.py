"""Entrada da Compra de Ingressos em Command-Driven: a caixa de entrada.

Pela caixa de entrada, `compra-ingressos.inbound`, chegam os comandos de quem pede uma compra e também os
eventos dos comandos que a própria Compra enviou, que vão para o Orchestration Control
(ConduzirCompra). O `kind` separa um do outro. Falhas técnicas vão para a DLQ.
"""
from __future__ import annotations

from comum.caixas import Caixas, Remetentes, mensagem_de_falha
from comum.web import json_loads
from nosso_cinema.compra_ingressos.aplicacao import ConduzirCompra, CriarCompra, ReservarAssentos

SOURCE = "compra-ingressos-msrv"
RESPOSTAS = "compra-ingressos.inbound"                             # o replyto da Compra: a própria caixa de entrada


class ComandoDesconhecido(Exception):
    """O canal recebeu um comando sem handler."""


class CaixaDaCompra:
    def __init__(self, criar: CriarCompra, reservar: ReservarAssentos, conduzir: ConduzirCompra, caixas: Caixas,
                 remetentes: Remetentes):
        self.criar, self.reservar, self.conduzir, self.caixas = criar, reservar, conduzir, caixas
        self.remetentes = remetentes

    # [livro:128]
    # [livro:138]
    async def tratar(self, m: dict) -> None:
        if m["kind"] != "command":                         # o evento, ou o erro, de um comando que a Compra enviou
            await self.tratar_resposta(m)
        else:                                              # um comando de quem pede
            await self.tratar_comando(m)

    async def tratar_comando(self, m: dict) -> None:
        self.remetentes.guardar(m)                         # a quem responder: o replyto de quem pediu
        await self.executar_comando(m["type"], m["data"], m["correlationid"])

    async def tratar_resposta(self, m: dict) -> None:
        # evento ou erro de um comando que a Compra enviou: o Orchestration Control decide o próximo passo
        await self.conduzir.executar(m["type"], "error" if m["kind"] == "error" else "event", m["data"],
                                     correlacao=m["correlationid"], mensagem_id=m["id"])
    # [/livro:138]
    # [/livro:128]

    async def executar_comando(self, tipo, d, c):
        if tipo == "CriarCompra":
            await self.criar.executar(d["clienteId"], d["sessaoId"], cpf=d.get("cpf"), correlacao=c, compra_id=d["compraId"])
        elif tipo == "ReservarAssentos":
            await self.reservar.executar(d["compraId"], d["assentos"], d.get("meias", 0), correlacao=c)
        else:
            raise ComandoDesconhecido(tipo)

    # [livro:139a]
    # uma só caixa, com prioridade: os eventos passam à frente dos comandos novos
    async def declarar(self, canal) -> None:
        await canal.declare_queue("compra-ingressos.inbound", durable=True, arguments={"x-max-priority": 1})
        await canal.set_qos(prefetch_count=20)
    # [/livro:139a]

    async def executar(self, canal) -> None:
        entrada = await canal.declare_queue("compra-ingressos.inbound", durable=True, arguments={"x-max-priority": 1})
        async with entrada.iterator() as mensagens:
            async for recebida in mensagens:
                async with recebida.process():
                    m = json_loads(recebida.body)
                    try:
                        await self.tratar(m)
                    except Exception as falha:                         # técnica: para a DLQ, com o original
                        await self.caixas.enviar("compra-ingressos.inbound.dlq", mensagem_de_falha(m, falha, SOURCE))
