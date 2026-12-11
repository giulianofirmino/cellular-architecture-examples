"""Saída do Sessão VAS: os serviços de domínio que compõem a sessão."""
from __future__ import annotations

import os

from comum.web import http

FILMES = os.environ.get("GESTAO_DE_FILMES", "http://gestao-filmes.nossocinema.internal")
SALAS = os.environ.get("SALAS", "http://salas.nossocinema.internal")
PRECOS = os.environ.get("PRECOS", "http://precos.nossocinema.internal")


class ServicosHttp:
    async def sessao(self, sessao_id):
        r = await http.get(f"{FILMES}/sessoes/{sessao_id}", timeout=0.3)
        return r.json() if r.ok else None

    async def filme(self, filme_id):
        return (await http.get(f"{FILMES}/filmes/{filme_id}", timeout=0.3)).json()

    async def assentos_livres(self, sessao_id):
        return (await http.get(f"{SALAS}/sessoes/{sessao_id}/assentos", params={"livres": "true"}, timeout=0.3)).json()

    async def preco(self, sessao_id, cliente):
        params = {"meiaEntrada": str(bool(cliente and cliente.meia_entrada)).lower()}
        return (await http.get(f"{PRECOS}/sessoes/{sessao_id}", params=params, timeout=0.3)).json()
