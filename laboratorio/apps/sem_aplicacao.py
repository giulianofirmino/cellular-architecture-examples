"""Página do laboratório para as arquiteturas cuja aplicação ainda não roda como serviço.

Responde em http://localhost:8000 com o que está disponível: a infraestrutura no ar, os testes, a
documentação das APIs no portal e os comandos para explorar a arquitetura dentro do contêiner.
"""
from __future__ import annotations

import json as _json
import os
import pathlib

from comum.web import app, json

RAIZ = pathlib.Path(__file__).resolve().parents[2]


def montar():
    nome = os.environ.get("ARQUITETURA", "monolithic")
    arq = _json.loads((RAIZ / "laboratorio" / "arquiteturas.json").read_text(encoding="utf-8"))[nome]

    @app.get("/")
    async def inicio(req):
        return json({
            "arquitetura": arq["nome"],
            "descricao": arq["descricao"],
            "situacao": "infraestrutura no ar; a aplicação desta arquitetura ainda não roda como serviço no laboratório",
            "infraestrutura": arq["infra"],
            "documentacao": f"http://localhost:8080/#{nome}",
            "testar": [f"python cinema.py testar {nome}", f"python cinema.py shell {nome}"],
            "testes": arq["testes"],
            "notas": arq.get("notas"),
        })
    return app
