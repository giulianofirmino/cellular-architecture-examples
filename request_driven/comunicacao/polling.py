"""Request-Polling: o serviço aceita o pedido e devolve onde acompanhar; quem pediu consulta a situação."""
from __future__ import annotations

import asyncio
import time
from uuid import uuid4

from comum.pendente import pendente
from comum.web import Requisicao, app, em_segundo_plano, http, json, resposta

pagamentos = pendente("pagamentos", "repositório dos pagamentos: gravar e obter")
cobrar = pendente("cobrar", "caso de uso que cobra o PIX e atualiza a situação")
CARRINHO = "https://carrinho-compras.nossocinema.internal"


# [livro:rcp_polling_servidor]
@app.post("/v1/pagamentos")                               # no Carrinho de Compras
async def pagar(req: Requisicao):
    pagamento = {"id": str(uuid4()), **req.json(), "situacao": "PROCESSANDO"}
    await pagamentos.gravar(pagamento)
    em_segundo_plano(cobrar.executar(pagamento))
    return resposta(202, {"id": pagamento["id"]}, {
        "Location": f"/v1/pagamentos/{pagamento['id']}/situacao",   # onde acompanhar
        "Retry-After": "2"})                                         # de quanto em quanto tempo


@app.get("/v1/pagamentos/{id}/situacao")
async def situacao(req: Requisicao):
    p = await pagamentos.obter(req.params["id"])
    if p["situacao"] == "PROCESSANDO":
        return resposta(200, {"situacao": "PROCESSANDO"}, {"Retry-After": "2"})
    return resposta(303, None, {"Location": f"/v1/pagamentos/{p['id']}"})   # pronto: veja o resultado
# [/livro:rcp_polling_servidor]


# [livro:rcp_polling_cliente]
async def pagar_e_acompanhar(pedido: dict, prazo: float = 120.0) -> dict:   # na Compra de Ingressos
    r = await http.post(f"{CARRINHO}/v1/pagamentos", json=pedido, headers={"Idempotency-Key": pedido["compraId"]})
    situacao, limite = r.headers["Location"], time.monotonic() + prazo
    while time.monotonic() < limite:                      # com prazo: a consulta não pode ser eterna
        await asyncio.sleep(int(r.headers.get("Retry-After", "2")))   # o intervalo é do servidor
        r = await http.get(f"{CARRINHO}{situacao}", follow_redirects=True)
        if r.json().get("situacao") != "PROCESSANDO":
            return r.json()                               # o 303 levou ao pagamento concluído
    raise TimeoutError(f"pagamento sem resultado em {prazo} s")
# [/livro:rcp_polling_cliente]
