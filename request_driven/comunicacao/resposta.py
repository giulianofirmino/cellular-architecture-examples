"""Request-Response: quem chama espera, e o resultado volta na própria chamada."""
from __future__ import annotations

from comum.web import Requisicao, app, http, json

GESTAO_DE_FILMES = "http://gestao-filmes.nossocinema.internal"


# [livro:rcp_resposta]
@app.get("/v1/sessoes/{id}")                              # no BFF: a tela espera a sessão
async def sessao(req: Requisicao):
    r = await http.get(f"{GESTAO_DE_FILMES}/v1/sessoes/{req.params['id']}", timeout=2.0)   # espera, com prazo
    return json(r.json())                                 # 200, com o resultado na mesma chamada
# [/livro:rcp_resposta]
