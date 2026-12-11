"""Entrada HTTP do BFF do aplicativo, mantido pela equipe do aplicativo."""
from __future__ import annotations

import os

from comum.web import app, http, json

from ...modelo.ingresso import ingresso_da_tela

EMISSAO = os.environ.get("EMISSAO_DE_INGRESSOS", "http://emissao-ingressos.nossocinema.internal")


# [livro:29]
# app-bff: tela "Meus ingressos" do aplicativo
@app.get("/app/ingressos")
async def meus_ingressos(req):
    ingressos = (await http.get(f"{EMISSAO}/ingressos", params={"clienteId": req.cliente_id, "ativos": "true"})).json()
    return json([ingresso_da_tela(i) for i in ingressos])
# [/livro:29]
