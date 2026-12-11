"""Quadro compartilhado (blackboard): os agentes pegam tarefas abertas no quadro e registram o resultado."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel
from agentic.modelos import MODELO_RACIOCINIO

try:
    from langchain.agents import create_agent
except ImportError:
    from agentic._ausente import create_agent


# [livro:ag_blackboard_quadro]
QUADRO = """
CREATE TABLE IF NOT EXISTS quadro (
  id          BIGSERIAL PRIMARY KEY,
  objetivo    TEXT NOT NULL,                       -- 'estreia:planeta-areia-3'
  competencia TEXT NOT NULL,                       -- quem pode pegar a tarefa
  descricao   TEXT NOT NULL,
  situacao    TEXT NOT NULL DEFAULT 'aberta',      -- aberta, em_execucao, concluida
  agente      TEXT,                                -- quem pegou
  resultado   TEXT,                                -- o que registrou
  criada_por  TEXT NOT NULL,
  momento     TIMESTAMPTZ NOT NULL DEFAULT now())"""


async def pegar(banco, competencia: str, agente: str):
    """Pega a próxima tarefa aberta da competência; dois agentes nunca pegam a mesma."""
    return await banco.fetchrow("""
        UPDATE quadro SET situacao = 'em_execucao', agente = $2
         WHERE id = (SELECT id FROM quadro WHERE situacao = 'aberta' AND competencia = $1
                      ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED)
        RETURNING *""", competencia, agente)
# [/livro:ag_blackboard_quadro]


# [livro:ag_blackboard_agente]
class NovaTarefa(BaseModel):
    competencia: Literal["salas", "divulgacao", "pre_venda"]
    descricao: str


class Contribuicao(BaseModel):
    resultado: str
    novas_tarefas: list[NovaTarefa] = []                 # o que o resultado revelou que falta fazer


salas = create_agent(MODELO_RACIOCINIO, tools=[],      # ferramentas de salas e sessões
                     response_format=Contribuicao,
                     system_prompt="Você reserva as salas das estreias do Nosso Cinema.")


async def registrar(banco, tarefa, c: Contribuicao, agente: str) -> None:
    async with banco.transaction():                       # o resultado e as novas tarefas, juntos
        await banco.execute("UPDATE quadro SET situacao = 'concluida', resultado = $2 WHERE id = $1",
                            tarefa["id"], c.resultado)
        for n in c.novas_tarefas:
            await banco.execute("INSERT INTO quadro (objetivo, competencia, descricao, criada_por) "
                                "VALUES ($1, $2, $3, $4)", tarefa["objetivo"], n.competencia, n.descricao, agente)


async def trabalhar(banco, competencia: str, agente: str, especialista) -> None:
    while tarefa := await pegar(banco, competencia, agente):
        feito = await banco.fetch("SELECT competencia, descricao, resultado FROM quadro "
                                  "WHERE objetivo = $1 AND situacao = 'concluida'", tarefa["objetivo"])
        r = await especialista.ainvoke({"messages": [{"role": "user", "content":
            f"Tarefa: {tarefa['descricao']}\nJá registrado no quadro: {[dict(x) for x in feito]}"}]})
        await registrar(banco, tarefa, r["structured_response"], agente)
# [/livro:ag_blackboard_agente]
