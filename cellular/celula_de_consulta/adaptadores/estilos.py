"""Consultation Cell (Consulta de Filmes): os adaptadores de cada estilo."""
from __future__ import annotations

import os

from comum.caixas import comando
from comum.canais import consumir, publicar
from comum.web import app, http, json, resposta

from ..aplicacao.programacao import ComporProgramacao, LerProgramacao, Projetar

FILMES = os.environ.get("FILMES", "http://gestao-filmes")
SOURCE = "consulta-filmes"
WEBHOOK = os.environ.get("CONSULTA_FILMES", "https://consulta-filmes.nossocinema.internal") + "/callbacks/respostas"


class GestaoFilmesHttp:
    # [livro:230]
    async def filme(self, filme_id):
        return (await http.get(f"{FILMES}/filmes/{filme_id}")).json()

    async def sessoes(self, filme_id):
        return (await http.get(f"{FILMES}/sessoes", params={"filmeId": filme_id})).json()
    # [/livro:230]


def request_driven(compor: ComporProgramacao):
    # [livro:230]
    @app.get("/programacao/{filmeId}")
    async def programacao(req):
        return json(await compor.executar(req.params["filmeId"]))
    # [/livro:230]


def rotas_de_leitura(ler: LerProgramacao):
    # [livro:231]
    @app.get("/programacao/{filmeId}")
    async def programacao(req):
        return json(await ler.executar(req.params["filmeId"]))       # o endpoint é o mesmo nos outros estilos
    # [/livro:231]


def projection_no_canal(projetar: Projetar):
    # [livro:231]
    # [livro:233]
    # eventos levados por um padrão a partir de gestao-filmes.outbound
    consumir("consulta-filmes.inbound", lambda e: projetar.executar(e["type"], e["data"]))
    # [/livro:233]
    # [/livro:231]


def result_composition():
    """Command-Driven: a célula não tem canal de entrada. A consulta chega pelo endpoint, o VAS pede as
    partes por comandos e uma Projection recebe as respostas pelo webhook e compõe o resultado."""
    pendentes: dict[str, dict] = {}                    # correlationid -> pedido original e partes recebidas

    # [livro:232]
    @app.post("/consultas/programacao")                # a consulta chega pelo endpoint, com o replyto do BFF
    async def ao_pedir(req):
        pedido = req.json()
        pendentes[pedido["correlationid"]] = {"pedido": pedido, "partes": {}}
        for tipo in ("ConsultarFilme", "ConsultarSessoes"):   # consultas a outras células são comandos
            await publicar("consulta-filmes.outbound", comando(tipo, pedido["data"], pedido["correlationid"],
                                                               SOURCE, WEBHOOK))
        return json({"correlationid": pedido["correlationid"]}, status=202)

    @app.post("/callbacks/respostas")                  # a Projection: Result Composition das respostas
    async def ao_responder(req):
        r = req.json()
        p = pendentes.get(r["correlationid"])
        if p is not None:
            p["partes"][r["type"]] = r["data"]
            if len(p["partes"]) == 2:                  # completa: responde ao webhook de quem perguntou
                pedido = pendentes.pop(r["correlationid"])["pedido"]
                await http.post(pedido["replyto"], json={"kind": "result", "type": "ProgramacaoConsultada",
                                "correlationid": pedido["correlationid"],
                                "data": {**p["partes"]["FilmeConsultado"], "sessoes": p["partes"]["SessoesConsultadas"]}})
        return resposta(204)
    # [/livro:232]


def projection_de_sinais(projetar: Projetar, signals):
    # [livro:234]
    for tipo in ("FilmeCadastrado", "SessaoProgramada", "SessaoAlterada", "SessaoCancelada"):
        signals.on(tipo, lambda e: projetar.executar(e.type, e.data))
    # [/livro:234]
