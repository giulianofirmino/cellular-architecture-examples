"""Entrada HTTP do Sessão VAS: os BFFs pedem a sessão pronta e só a adaptam à sua tela."""
from __future__ import annotations

from comum.web import app, json, resposta

from ...aplicacao.sessao_completa import PreVendaRestrita, SessaoCompleta, SessaoIndisponivel


def rotas(sessao_completa: SessaoCompleta):
    # [livro:33]
    # sessao-vas
    @app.get("/sessoes/{id}")
    async def sessao(req):
        try:
            return json(await sessao_completa.executar(req.params["id"], req.cliente))
        except SessaoIndisponivel:
            return resposta(404)
        except PreVendaRestrita:
            return resposta(403)
    # [/livro:33]
