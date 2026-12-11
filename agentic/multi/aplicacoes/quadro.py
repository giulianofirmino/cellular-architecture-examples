"""Quadro compartilhado entre aplicações: o quadro é um serviço, e cada agente, uma aplicação que o consulta."""
from __future__ import annotations

from agentic.multi.blackboard import Contribuicao, pegar, registrar
from comum.pendente import pendente
from comum.web import Requisicao, app, json, resposta, http

QUADRO = "http://quadro.nosso-cinema"
banco = pendente("banco", "pool do PostgreSQL da aplicação do quadro (asyncpg)")


# [livro:ag_multiapp_quadro]
# na aplicação do quadro: dona da tabela, expõe pegar e registrar
@app.post("/tarefas/pegar")
async def pegar_tarefa(req: Requisicao):
    m = req.json()
    tarefa = await pegar(banco, m["competencia"], m["agente"])   # trava a linha: ninguém pega a mesma
    return json(dict(tarefa)) if tarefa else resposta(204)


@app.post("/tarefas/{id}/resultado")
async def registrar_resultado(req: Requisicao):
    m = req.json()
    tarefa = {"id": int(req.params["id"]), "objetivo": m["objetivo"]}
    await registrar(banco, tarefa, Contribuicao(**m["contribuicao"]), m["agente"])
    return resposta(204)


@app.get("/objetivos/{objetivo}/concluidas")
async def concluidas(req: Requisicao):
    linhas = await banco.fetch("SELECT competencia, descricao, resultado FROM quadro "
                                     "WHERE objetivo = $1 AND situacao = 'concluida'", req.params["objetivo"])
    return json([dict(x) for x in linhas])
# [/livro:ag_multiapp_quadro]


# [livro:ag_multiapp_agente_quadro]
# na aplicação de cada agente: pega o que sabe fazer, executa e registra
async def trabalhar(competencia: str, agente: str, especialista) -> None:
    while (r := await http.post(f"{QUADRO}/tarefas/pegar", json={"competencia": competencia, "agente": agente})).status_code == 200:
        tarefa = r.json()
        feito = (await http.get(f"{QUADRO}/objetivos/{tarefa['objetivo']}/concluidas")).json()
        s = await especialista.ainvoke({"messages": [{"role": "user", "content":
            f"Tarefa: {tarefa['descricao']}\nJá registrado no quadro: {feito}"}]})
        await http.post(f"{QUADRO}/tarefas/{tarefa['id']}/resultado", json={
            "objetivo": tarefa["objetivo"], "agente": agente,
            "contribuicao": s["structured_response"].model_dump()})
# [/livro:ag_multiapp_agente_quadro]
