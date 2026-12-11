"""Runtime de um serviço do Nosso Cinema no laboratório: um contêiner por aplicação.

Cada contêiner recebe, pelo compose da arquitetura, as variáveis ARQUITETURA, SERVICO e PASTA (e EXECUTAVEL,
quando a aplicação já roda de verdade). Ao subir, ele:

1. importa os módulos da sua aplicação (PASTA) e registra quais carregaram;
2. se a aplicação já roda (EXECUTAVEL), monta a composição dela e responde às rotas de verdade;
   senão, responde a cada rota do seu contrato (OpenAPI) com 501, dizendo o arquivo e a linha onde ela
   está implementada, para que o caminho do teste fique claro mesmo antes de a aplicação rodar;
3. publica o próprio contrato e a própria saúde:
     GET /_saude          situação do serviço, módulos carregados e o que falta
     GET /_rotas          as rotas registradas
     GET /openapi.json    o contrato HTTP do serviço (quando ele tem rotas)
     GET /asyncapi.json   o contrato de mensagens ou sinais (?n=1, ?n=2... quando há mais de um)
     GET /docs            redireciona para o portal de docs (http://localhost:8080)

    python -m laboratorio.servidor laboratorio.servico --porta 8000     (é o que o Dockerfile roda)
"""
from __future__ import annotations

import importlib
import inspect
import json
import os
import pathlib
import traceback

from comum.web import Resposta, app, json as resposta_json

RAIZ = pathlib.Path(__file__).resolve().parents[1]
ARQUITETURA = os.environ.get("ARQUITETURA", "monolithic")
SERVICO = os.environ.get("SERVICO", "monolito")
PASTA = os.environ.get("PASTA", ARQUITETURA)
EXECUTAVEL = os.environ.get("EXECUTAVEL") or None
PORTAL = os.environ.get("PORTAL", "http://localhost:8080")


def importar_modulos() -> tuple[list[str], dict[str, str]]:
    carregados, falhas = [], {}
    base = RAIZ / PASTA
    arquivos = sorted(base.rglob("*.py")) if base.is_dir() else []
    for arquivo in arquivos:
        rel = arquivo.relative_to(RAIZ)
        if "testes" in rel.parts or arquivo.name == "__main__.py":
            continue
        modulo = ".".join(rel.with_suffix("").parts).removesuffix(".__init__")
        try:
            importlib.import_module(modulo)
            carregados.append(modulo)
        except Exception as erro:  # noqa: BLE001
            falhas[modulo] = f"{type(erro).__name__}: {erro}"
    return carregados, falhas


def contratos() -> tuple[dict | None, list[dict]]:
    pasta = RAIZ / "docs" / "api" / ARQUITETURA
    openapi = pasta / f"{SERVICO}.openapi.json"
    asyncapis = sorted(pasta.glob(f"{SERVICO}.*asyncapi.json"))
    return (json.loads(openapi.read_text(encoding="utf-8")) if openapi.exists() else None,
            [json.loads(a.read_text(encoding="utf-8")) for a in asyncapis])


def registrar_contrato(openapi: dict):
    """Cada rota do contrato responde 501 com o caminho até o código, enquanto a aplicação não roda."""
    for caminho, metodos in openapi.get("paths", {}).items():
        for metodo, op in metodos.items():
            verbo = "query" if metodo == "x-query" else metodo
            if verbo not in ("get", "post", "put", "patch", "delete", "query"):
                continue

            async def contrato(req, op=op, caminho=caminho, verbo=verbo):
                return resposta_json({
                    "situacao": "contrato",
                    "message": "Rota documentada; esta aplicação ainda não roda no laboratório.",
                    "operacao": f"{verbo.upper()} {caminho}",
                    "codigo": op.get("description", "").split("Código: ")[-1].strip(),
                    "recebido": {"params": req.params, "query": req.query,
                                 "corpo": req.json() if req.body else None},
                }, status=501)
            getattr(app, verbo)(caminho)(contrato)


async def montar():
    carregados, falhas = importar_modulos()
    openapi, asyncapis = contratos()
    situacao, erro_composicao = "contrato", None

    if EXECUTAVEL:
        try:
            resultado = importlib.import_module(EXECUTAVEL).montar()
            if inspect.isawaitable(resultado):
                await resultado
            situacao = "executando"
        except Exception as erro:  # noqa: BLE001
            traceback.print_exc()
            erro_composicao = f"{type(erro).__name__}: {erro}"
    if situacao == "contrato":
        app.rotas.clear()          # rotas registradas no import chamariam o que ainda é pendente: fica o contrato
        if openapi:
            registrar_contrato(openapi)

    @app.get("/_saude")
    async def saude(req):
        return resposta_json({
            "servico": SERVICO, "arquitetura": ARQUITETURA, "pasta": PASTA, "situacao": situacao,
            "descricao": {"executando": "a aplicação roda de verdade: as rotas chamam os casos de uso",
                          "contrato": "o contêiner do serviço está no ar com o seu contrato; as rotas respondem 501 "
                                      "com o arquivo de cada uma, até a aplicação rodar no laboratório"}[situacao],
            "modulos": {"carregados": len(carregados), "com_pendencia": falhas},
            "erro_composicao": erro_composicao,
            "contratos": {"openapi": "/openapi.json" if openapi else None,
                          "asyncapi": [f"/asyncapi.json?n={i + 1}" for i in range(len(asyncapis))]},
            "docs": f"{PORTAL}/#{ARQUITETURA}/{SERVICO}",
        })

    @app.get("/openapi.json")
    async def contrato_http(req):
        return resposta_json(openapi) if openapi else resposta_json({"message": "este serviço não tem rotas HTTP"}, 404)

    @app.get("/asyncapi.json")
    async def contrato_mensagens(req):
        n = int(req.query.get("n", 1)) - 1
        if 0 <= n < len(asyncapis):
            return resposta_json(asyncapis[n])
        return resposta_json({"message": "este serviço não publica nem consome mensagens"}, 404)

    @app.get("/docs")
    async def docs(req):
        return Resposta(302, None, {"Location": f"{PORTAL}/#{ARQUITETURA}/{SERVICO}"})

    print(f"[{SERVICO}] {situacao}: {len(carregados)} módulos carregados, {len(falhas)} com pendência", flush=True)
    for modulo, motivo in falhas.items():
        print(f"    pendência em {modulo}: {motivo}", flush=True)
    return app
