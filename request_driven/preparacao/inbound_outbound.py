"""Inbound and Outbound Adapters: os mesmos casos de uso com os adaptadores de cada arquitetura.

O caso de uso ConfirmarCompra é o mesmo nos dois inbounds; a porta Eventos é a mesma nos dois
outbounds. Só os adaptadores mudam: em Request-Driven, uma API e uma chamada a API externa; em
Event-Driven, um event handler e um evento no .outbound.
"""
from __future__ import annotations

import os

from comum.canais import consumir, publicar
from comum.web import app, http, json
from nosso_cinema.comum.modelo import novo_id

SOURCE = "compra-ingressos-msrv"
EMISSAO = os.environ.get("EMISSAO_DE_INGRESSOS", "http://emissao-ingressos.nossocinema.internal")


def inbound_request_driven(confirmar):
    # [livro:inout_rd_inbound]
    @app.post("/compras/{id}/confirmacao")             # inbound: uma API chamada por quem quer confirmar
    async def confirmar_compra(req):
        compra = await confirmar.executar(req.params["id"], correlacao=req.headers.get("X-Correlation-Id"))
        return json({"id": compra.id, "situacao": compra.situacao.value})
    # [/livro:inout_rd_inbound]
    return confirmar_compra


def inbound_event_driven(confirmar):
    # [livro:inout_ed_inbound]
    @consumir("carrinho-compras.outbound")             # inbound: um event handler dos eventos do Carrinho
    async def ao_pagamento_aprovado(e):
        if e["type"] == "PagamentoAprovado":
            await confirmar.executar(e["data"]["compraId"], correlacao=e["correlationid"])
    # [/livro:inout_ed_inbound]
    return ao_pagamento_aprovado


# [livro:inout_rd_outbound]
class EventosPorChamada:
    """Porta Eventos em Request-Driven: quem precisa saber da compra confirmada é chamado."""

    async def publicar(self, evento, correlacao=None):
        if evento.tipo == "CompraConfirmada":             # outbound: uma chamada a API externa
            await http.post(f"{EMISSAO}/ingressos", json=evento.dados(),
                            headers={"X-Correlation-Id": correlacao or evento.compra_id})
# [/livro:inout_rd_outbound]


# [livro:inout_ed_outbound]
class EventosNoOutbound:
    """Porta Eventos em Event-Driven: o fato vai para o tópico de saída; quem precisa, consome."""

    async def publicar(self, evento, correlacao=None):
        await publicar("compra-ingressos.outbound", {             # outbound: um evento no .outbound
            "id": novo_id(), "type": evento.tipo, "source": SOURCE,
            "correlationid": correlacao, "data": evento.dados(),
        }, chave=evento.compra_id)
# [/livro:inout_ed_outbound]
