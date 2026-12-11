"""Orchestration Control em Request-Driven, com a mesma ideia de um Workflow: os callbacks do fluxo passam por ele, que registra cada etapa e chama a próxima."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from comum.pendente import pendente
from comum.web import Requisicao, app, http, json, resposta

fluxos = pendente("fluxos", "repositório dos fluxos por correlationId: gravar, obter, atualizar e parados(desde)")
PM = "https://process-manager.nossocinema.internal"
BFF = "https://bff.nossocinema.internal/callbacks/compras"


# [livro:rd_pm_etapas]
ETAPAS = [                                                   # a sequência da compra, em um só lugar
    ("ReservarAssentos", "http://compra-ingressos/v1/compras/{compraId}/reserva"),
    ("AprovarPagamento", "http://carrinho-compras/v1/pagamentos"),
    ("EmitirIngressos", "http://emissao-ingressos/v1/emissoes"),
]


async def chamar(fluxo: dict, i: int) -> None:
    etapa, url = ETAPAS[i]
    fluxo["etapas"].append({"etapa": etapa, "situacao": "CHAMADA", "em": agora()})
    await fluxos.atualizar(fluxo)                            # registra antes de chamar
    await http.post(url.format(**fluxo["dados"]), json=fluxo["dados"], headers={
        "X-Correlation-Id": fluxo["id"], "Idempotency-Key": f"{fluxo['id']}:{etapa}",
        "X-Callback-Url": f"{PM}/callbacks/{fluxo['id']}/{etapa}"})   # o callback volta ao Orchestration Control
# [/livro:rd_pm_etapas]


# [livro:rd_pm_callbacks]
@app.post("/v1/fluxos/compra")                               # o BFF inicia o fluxo
async def iniciar(req: Requisicao):
    fluxo = {"id": req.headers["X-Correlation-Id"], "dados": req.json(), "etapas": [], "situacao": "EM_ANDAMENTO"}
    await fluxos.gravar(fluxo)
    await chamar(fluxo, 0)
    return json({"fluxo": fluxo["id"]}, status=202)


@app.post("/callbacks/{id}/{etapa}")                         # cada serviço devolve o resultado aqui
async def ao_concluir(req: Requisicao):
    fluxo, etapa, r = await fluxos.obter(req.params["id"]), req.params["etapa"], req.json()
    atual = fluxo["etapas"][-1]
    if atual["etapa"] != etapa or atual["situacao"] != "CHAMADA":
        return resposta(204)                                 # callback repetido ou fora de ordem
    atual.update(situacao="CONCLUIDA" if r["ok"] else "FALHOU", em=agora(), detalhe=r)
    i = [e for e, _ in ETAPAS].index(etapa)
    if not r["ok"] or i == len(ETAPAS) - 1:                  # falhou ou terminou: avisa o BFF
        fluxo["situacao"] = "CONCLUIDO" if r["ok"] else f"FALHOU_EM_{etapa}"
        await fluxos.atualizar(fluxo)
        await http.post(BFF, json={"fluxo": fluxo["id"], "situacao": fluxo["situacao"]})
    else:
        await chamar(fluxo, i + 1)                           # segue para a próxima etapa
    return resposta(204)


@app.get("/v1/fluxos/{id}")                                  # em que ponto está a compra
async def onde_esta(req: Requisicao):
    return json(await fluxos.obter(req.params["id"]))
# [/livro:rd_pm_callbacks]


# [livro:rd_pm_parados]
async def verificar_parados() -> None:                       # um Job, a cada minuto
    for fluxo in await fluxos.parados(desde=datetime.now(timezone.utc) - timedelta(minutes=5)):
        atual = fluxo["etapas"][-1]                          # a etapa que chamou e não teve resposta
        await http.post(BFF, json={"fluxo": fluxo["id"], "situacao": f"PARADO_EM_{atual['etapa']}"})
# [/livro:rd_pm_parados]


def agora() -> str:
    return datetime.now(timezone.utc).isoformat()
