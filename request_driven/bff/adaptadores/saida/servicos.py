"""Saídas do BFF: os clientes HTTP e gRPC dos serviços de domínio, que implementam as portas."""
from __future__ import annotations

import os

from comum.web import http
from request_driven.stubs import ComprasStub, CriarCompraRequest, ListarSessoesRequest, GestaoFilmesStub, canal

COMPRAS = os.environ.get("COMPRA_DE_INGRESSOS", "http://compra-ingressos.nossocinema.internal")
CARRINHO = os.environ.get("CARRINHO_DE_COMPRAS", "http://carrinho-compras.nossocinema.internal")
EMISSAO = os.environ.get("EMISSAO_DE_INGRESSOS", "http://emissao-ingressos.nossocinema.internal")
FILMES = os.environ.get("GESTAO_DE_FILMES", "http://gestao-filmes.nossocinema.internal")


class CompraIngressosHttp:
    def __init__(self):
        self.grpc = ComprasStub(canal("compras"))

    # [livro:47]
    async def criar(self, pedido: dict, prazo: float) -> dict:
        resposta = await self.grpc.Criar(CriarCompraRequest(cliente_id=pedido["clienteId"], sessao_id=pedido["sessaoId"],
                                                            assentos=pedido["assentos"]),
                                         timeout=prazo)                  # o prazo segue com a chamada
        return {"id": resposta.id, "situacao": resposta.situacao, "total": resposta.valor}
    # [/livro:47]

    async def do_cliente(self, cliente_id):
        return (await http.get(f"{COMPRAS}/compras", params={"clienteId": cliente_id}, timeout=0.5)).json()

    async def do_dia(self, cinema_id, data):
        return (await http.get(f"{COMPRAS}/compras", params={"cinemaId": cinema_id, "data": data})).json()


class CarrinhoDeComprasHttp:
    async def autorizar(self, compra_id, valor):
        return (await http.post(f"{CARRINHO}/pagamentos", json={"compraId": compra_id, "valor": valor},
                                headers={"Idempotency-Key": f"pagar-{compra_id}"}, timeout=1.5)).json()

    async def pagamentos_das_compras(self, compra_ids):
        return (await http.get(f"{CARRINHO}/pagamentos", params={"compraIds": ",".join(compra_ids)})).json()


class EmissaoDeIngressosHttp:
    async def ingressos_das_compras(self, compra_ids):
        return (await http.get(f"{EMISSAO}/ingressos", params={"compraIds": ",".join(compra_ids)})).json()


class GestaoFilmesGrpc:
    def __init__(self):
        self.gestao_filmes = GestaoFilmesStub(canal("gestao_filmes"))

    # [livro:17]
    # cliente gerado a partir do .proto
    async def listar_sessoes(self, filme_id: str, data: str) -> list[dict]:
        resposta = await self.gestao_filmes.ListarSessoes(
            ListarSessoesRequest(filme_id=filme_id, data=data), timeout=0.5)
        # [omitir]
        return [{"id": s.id, "sala": s.sala, "inicio": s.inicio, "preco": s.preco} for s in resposta.sessoes]
        # [/omitir]
    # [/livro:17]

    async def em_cartaz(self, cinema_id, timeout=None):
        return (await http.get(f"{FILMES}/filmes", params={"cinemaId": cinema_id}, timeout=timeout or 0.5)).json()

    async def sessoes_de_hoje(self, cinema_id):
        return (await http.get(f"{FILMES}/sessoes", params={"cinemaId": cinema_id, "data": "hoje"})).json()

    async def filmes(self, ids):
        return (await http.get(f"{FILMES}/filmes", params={"ids": ",".join(sorted(ids))})).json()
