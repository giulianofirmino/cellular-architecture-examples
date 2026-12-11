"""Short Polling e Long Polling: quem quer saber pergunta; o que muda é quanto tempo a pergunta espera."""
from __future__ import annotations

import asyncio

from comum.pendente import pendente
from comum.web import Requisicao, app, http, json

compras = pendente("compras", "modelo de leitura das compras: obter e mudou(compra_id, versao)")
BFF = "https://bff.nossocinema.com.br"


# [livro:st_short_polling]
async def acompanhar_curto(compra_id: str) -> dict:          # no cliente: pergunta de tempos em tempos
    while True:
        compra = (await http.get(f"{BFF}/v1/compras/{compra_id}")).json()   # responde na hora, mudou ou não
        if compra["situacao"] != "PROCESSANDO":
            return compra
        await asyncio.sleep(3)                               # a maior parte das perguntas volta igual
# [/livro:st_short_polling]


# [livro:st_long_polling]
@app.get("/v1/compras/{id}/mudancas")                        # no BFF: segura a pergunta até haver novidade
async def mudancas(req: Requisicao):
    compra_id, versao = req.params["id"], int(req.query.get("depoisDe", "0"))
    try:                                                     # espera a mudança, com um teto de 30 s
        await asyncio.wait_for(compras.mudou(compra_id, versao), timeout=30)
    except asyncio.TimeoutError:
        return json(None, status=204)                        # nada mudou: o cliente pergunta de novo
    return json(await compras.obter(compra_id))              # a resposta já é a novidade


async def acompanhar_longo(compra_id: str) -> dict:          # no cliente: uma pergunta aberta por vez
    versao = 0
    while True:
        r = await http.get(f"{BFF}/v1/compras/{compra_id}/mudancas", params={"depoisDe": versao}, timeout=35)
        if r.status == 200:
            compra, versao = r.json(), r.json()["versao"]
            if compra["situacao"] != "PROCESSANDO":
                return compra
# [/livro:st_long_polling]
