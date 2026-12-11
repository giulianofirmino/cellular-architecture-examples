"""Entrada do Carrinho de Compras em Command-Driven: o Command Handler da caixa `carrinho-compras.inbound`.

Um único canal de comandos. O handler traduz cada comando no caso de uso; o comando marcado
como final pelo re-executor não é executado e vira um erro, respondido a quem pediu.
"""
from __future__ import annotations

from comum.caixas import Caixas, Remetentes, mensagem_de_falha
from nosso_cinema.carrinho_compras.aplicacao import AprovarPagamento, EstornarPagamento
from nosso_cinema.carrinho_compras.modelo import PagamentoRecusado

SOURCE = "carrinho-compras-msrv"


class ComandoDesconhecido(Exception):
    pass


class CaixaDoCarrinho:
    def __init__(self, aprovar: AprovarPagamento, estornar: EstornarPagamento, resultados, caixas: Caixas,
                 remetentes: Remetentes):
        self.aprovar, self.estornar, self.resultados, self.caixas = aprovar, estornar, resultados, caixas
        self.remetentes = remetentes                       # resultados: RespostasAoRemetente

    # [livro:136]
    # [livro:134b]
    async def tratar(self, cmd: dict, headers: dict) -> None:
        self.remetentes.guardar(cmd)                       # a resposta vai para o replyto de quem pediu
        # [so:134b]
        # o comando final não é executado: um erro (kind: error) volta para quem pediu
        # [/so]
        # [sem:136]
        if headers.get("final") == "true":
            return await self.resultados.publicar(PagamentoRecusado(cmd["data"]["compraId"], "", "FALHA_TECNICA",
                                                                    "falha técnica persistente"), cmd["correlationid"])
        # [/sem]
        # [omitir@134b]
        handlers = {
            "AprovarPagamento":  lambda d: self.aprovar.executar(d["compraId"], d["valor"], chave=cmd["id"],
                                                                 correlacao=cmd["correlationid"]),   # casos de uso
            "EstornarPagamento": lambda d: self.estornar.executar(d["compraId"], cmd["correlationid"]),
        }
        try:
            if cmd["type"] not in handlers:
                raise ComandoDesconhecido(cmd["type"])
            await handlers[cmd["type"]](cmd["data"])
        except Exception as falha:
            await self.caixas.enviar("carrinho-compras.inbound.dlq", mensagem_de_falha(cmd, falha, SOURCE))
        # [/omitir]
    # [/livro:134b]
    # [/livro:136]

    async def executar(self, canal) -> None:
        from comum.web import json_loads
        fila = await canal.declare_queue("carrinho-compras.inbound", durable=True)
        async with fila.iterator() as mensagens:
            async for m in mensagens:
                async with m.process():
                    cmd = json_loads(m.body)
                    await self.tratar(cmd, cmd.get("headers", {}))        # final/tentativas, do re-executor
