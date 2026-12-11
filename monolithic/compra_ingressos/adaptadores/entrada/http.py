"""Entrada HTTP da Compra de Ingressos no monólito: recebe a requisição, chama o caso de uso e
monta a resposta. Recusas de negócio viram 4xx; o resto sobe para o servidor (5xx)."""
from __future__ import annotations

from comum.web import app, json, resposta
from nosso_cinema.comum.modelo import RegraDeNegocio
from nosso_cinema.compra_ingressos.aplicacao import ConsultarCompra, CriarCompra, ReservarAssentos


def rotas(criar: CriarCompra, reservar: ReservarAssentos, consultar: ConsultarCompra):
    @app.post("/compras")
    async def criar_compra(req):
        pedido = req.json()
        try:
            compra = await criar.executar(pedido["clienteId"], pedido["sessaoId"], idade=pedido.get("idade"))
        except RegraDeNegocio as recusa:
            return json({"code": recusa.codigo, "message": str(recusa)}, status=422)
        return json({"id": compra.id, "situacao": compra.situacao.value}, status=201)

    @app.post("/compras/{id}/assentos")
    async def reservar_assentos(req):
        compra = await reservar.executar(req.params["id"], req.json()["assentos"])
        return json({"id": compra.id, "situacao": compra.situacao.value, "valor": compra.valor.centavos})

    @app.get("/compras/{id}")
    async def consultar_compra(req):
        compra = await consultar.executar(req.params["id"])
        if compra is None:
            return resposta(404)
        return json({"id": compra.id, "situacao": compra.situacao.value, "assentos": compra.assentos})
