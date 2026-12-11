"""Saída da Compra de Ingressos para o Carrinho de Compras.

Implementa a porta Comandos para os passos de pagamento da orquestração: o comando
AprovarPagamento vira uma chamada ao Carrinho. Aqui ficam os detalhes que não são do domínio:
cabeçalhos (correlationId, chave de idempotência), prazo, circuit breaker e a URL de retorno.
"""
from __future__ import annotations

import logging
import os

from comum.resiliencia import CircuitBreaker
from comum.web import http
from request_driven.stubs import AprovarPagamentoRequest, CarrinhoStub, canal

log = logging.getLogger("compra-ingressos")
CARRINHO_DE_COMPRAS = os.environ.get("CARRINHO_DE_COMPRAS", "http://carrinho-compras.nossocinema.internal")
COMPRAS = os.environ.get("COMPRA_DE_INGRESSOS", "https://compra-ingressos.nossocinema.internal")


class PagamentoIndisponivel(Exception):
    """Falha técnica: o Carrinho de Compras não está aceitando autorizações agora."""


class CarrinhoGrpc:
    """Autorização síncrona: o resultado volta na própria chamada."""

    def __init__(self, token: str):
        self.stub, self.token = CarrinhoStub(canal("carrinho")), token

    # [livro:20]
    async def aprovar(self, compra_id: str, valor: int, correlacao: str):
        metadata = [
            ("authorization", f"Bearer {self.token}"),
            ("x-source", "compra-ingressos-msrv"),
            ("x-correlation-id", correlacao),
            ("idempotency-key", f"aprovar-pagamento-{compra_id}"),
        ]
        return await self.stub.AprovarPagamento(
            AprovarPagamentoRequest(compra_id=compra_id, valor=valor, moeda="BRL"),
            metadata=metadata, timeout=3.0)                     # prazo de 3 s
    # [/livro:20]


# [livro:41]
def indisponivel(pedido):
    raise PagamentoIndisponivel("Tente novamente em alguns instantes")


def disjuntor_do_carrinho(carrinho: CarrinhoGrpc) -> CircuitBreaker:
    return CircuitBreaker(
        lambda pedido: carrinho.aprovar(**pedido),
        volume_minimo=20,          # avalia a partir de 20 chamadas
        limite_de_falhas=0.5,      # abre com 50% de falhas
        reabrir_apos=30,           # depois de 30 s, fica meio aberto e testa uma chamada
        fallback=indisponivel,
        ao_abrir=lambda: log.warning("circuito do Carrinho de Compras aberto"),
        ao_fechar=lambda: log.info("circuito do Carrinho de Compras fechado"),
    )
# [/livro:41]


# [livro:42]
def disjuntor_com_versao_anterior(v2: CarrinhoGrpc, v1: CarrinhoGrpc) -> CircuitBreaker:
    return CircuitBreaker(
        lambda pedido: v2.aprovar(**pedido),
        volume_minimo=20, limite_de_falhas=0.5, reabrir_apos=30,
        # circuito aberto: a autorização vai para a versão anterior (ou para outro gateway)
        fallback=lambda pedido: v1.aprovar(**pedido),
    )
# [/livro:42]


class PagamentosPorCallback:
    """Porta Comandos (passo "pagamentos"): pede o pagamento e não espera; o resultado chega
    em /callbacks/pagamento, que o entrega à orquestração."""

    # [livro:49]
    async def enviar(self, destino: str, tipo: str, dados: dict, correlacao: str | None = None) -> None:
        # [omitir]
        if tipo == "EstornarPagamento":
            await http.post(f"{CARRINHO_DE_COMPRAS}/pagamentos/{dados['compraId']}/estorno",
                            headers={"Idempotency-Key": f"estornar-{dados['compraId']}", "X-Correlation-Id": correlacao})
            return
        # [/omitir]
        resposta = await http.post(f"{CARRINHO_DE_COMPRAS}/pagamentos",
            headers={"Idempotency-Key": f"pagar-{dados['compraId']}", "X-Correlation-Id": correlacao},
            json={"compraId": dados["compraId"], "valor": dados["valor"],
                  "callbackUrl": f"{COMPRAS}/callbacks/pagamento"})
        # resposta.status == 202: o Carrinho aceitou e vai chamar a URL de retorno
        # [omitir]
        if resposta.status != 202:
            raise PagamentoIndisponivel(resposta.status)
        # [/omitir]
    # [/livro:49]


# [livro:23]
async def registrar_webhook(configuracao) -> None:
    """Na implantação: registra a URL que o Carrinho de Compras deve chamar e guarda o segredo."""
    resposta = await http.post(f"{CARRINHO_DE_COMPRAS}/webhooks", json={
        "evento": "PagamentoAprovado",
        "url": f"{COMPRAS}/webhooks/pagamento"})
    await configuracao.salvar("segredoPagamento", resposta.json()["segredo"])
# [/livro:23]
