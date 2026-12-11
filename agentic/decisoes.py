"""Decisões dos agentes: internas, no serviço do próprio agente, ou compartilhadas, em um Decision Store."""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal
from uuid import uuid4

from pydantic import BaseModel, Field
from agentic.modelos import MODELO_RACIOCINIO

try:
    from langchain.agents import create_agent
    from langchain.tools import tool
except ImportError:                                       # pip install -r agentic/requirements.txt
    from agentic._ausente import create_agent, tool


# [livro:ag_decisao]
class Decisao(BaseModel):
    """O que o agente decidiu e por quê: a saída estruturada de cada execução."""
    acao: str = Field(description="o que foi decidido, em uma frase")
    justificativa: str = Field(description="por que, a partir do que foi consultado")
    fontes: list[str] = Field(description="documentos, consultas e ferramentas que basearam a decisão")
    confianca: Literal["alta", "media", "baixa"]
    revisao_humana: bool = Field(description="se uma pessoa precisa confirmar antes de valer")


class RegistroDecisao(Decisao):
    id: str
    agente: str
    versao: str                                           # o modelo e as instruções que decidiram
    conversa: str
    momento: datetime
    autor: Literal["agente", "pessoa"] = "agente"
    substitui: str | None = None                          # a decisão que esta corrige
    entidades: list[str] = []                             # sobre o que se decidiu: "cliente:42", "sessao:9001"
# [/livro:ag_decisao]


# [livro:ag_decisao_registrar]
class Decisoes:
    """O registro de decisões: só acrescenta, nunca altera. Interno ao agente ou dentro do Decision Store."""
    def __init__(self, banco, agente: str, versao: str, embeddings=None):
        self.banco, self.agente, self.versao = banco, agente, versao      # banco: asyncpg
        self.embeddings = embeddings                      # no Decision Store, para buscar precedentes

    async def registrar(self, conversa: str, d: Decisao, autor: str = "agente", agente: str | None = None,
                        substitui: str | None = None, entidades: list[str] | None = None) -> RegistroDecisao:
        r = RegistroDecisao(**d.model_dump(), id=str(uuid4()), agente=agente or self.agente, versao=self.versao,
                            conversa=conversa, momento=datetime.now(timezone.utc), autor=autor, substitui=substitui,
                            entidades=entidades or [])
        vetor = str(await self.embeddings.aembed_query(f"{r.acao}. {r.justificativa}")) if self.embeddings else None
        await self.banco.execute(
            "INSERT INTO decisoes (id, conversa, agente, autor, versao, acao, justificativa, fontes, confianca,"
            " revisao_humana, substitui, entidades, situacao_vetor, momento)"
            " VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12, $13::vector, $14)",
            r.id, r.conversa, r.agente, r.autor, r.versao, r.acao, r.justificativa, json.dumps(r.fontes),
            r.confianca, r.revisao_humana, r.substitui, r.entidades, vetor, r.momento)
        return r

    async def corrigir(self, decisao_id: str, pessoa: str, acao: str, justificativa: str) -> RegistroDecisao:
        """A correção de uma pessoa é uma nova decisão, que os agentes passam a ler como exemplo."""
        original = await self.banco.fetchrow("SELECT conversa, fontes, entidades FROM decisoes WHERE id = $1",
                                             decisao_id)
        correcao = Decisao(acao=acao, justificativa=justificativa, fontes=json.loads(original["fontes"]),
                           confianca="alta", revisao_humana=False)
        return await self.registrar(original["conversa"], correcao, autor="pessoa", agente=pessoa,
                                    substitui=decisao_id, entidades=list(original["entidades"]))
# [/livro:ag_decisao_registrar]


# [livro:ag_decisao_consultas]
class ConsultasDecisoes:
    """As consultas do Decision Store. Agentes e console perguntam ao serviço; ninguém lê o banco por fora."""
    def __init__(self, banco, embeddings):
        self.banco, self.embeddings = banco, embeddings    # embeddings: o mesmo modelo usado ao registrar

    async def da_conversa(self, conversa: str, ate: datetime | None = None) -> list[dict]:
        """O que já foi decidido no caso, e o que valia em um momento passado."""
        return await self._buscar("conversa = $1 AND momento <= $2", conversa, ate or datetime.now(timezone.utc))

    async def da_entidade(self, entidade: str) -> list[dict]:
        """Tudo o que já se decidiu sobre um cliente ou uma sessão, em qualquer conversa e por qualquer agente."""
        return await self._buscar("$1 = ANY(entidades)", entidade)

    async def precedentes(self, situacao: str, k: int = 5) -> list[dict]:
        """Casos parecidos já decididos, com as correções das pessoas primeiro: a jurisprudência dos agentes."""
        vetor = await self.embeddings.aembed_query(situacao)
        linhas = await self.banco.fetch(
            "SELECT acao, justificativa, autor, agente, substitui FROM"
            " (SELECT *, situacao_vetor <=> $1::vector AS distancia FROM decisoes"
            "  ORDER BY distancia LIMIT $2 * 4) parecidos"
            " ORDER BY (autor = 'pessoa') DESC, distancia LIMIT $2", str(vetor), k)
        return [dict(l) for l in linhas]

    async def para_revisar(self) -> list[dict]:
        return await self._buscar("revisao_humana AND NOT EXISTS"
                                  " (SELECT 1 FROM decisoes c WHERE c.substitui = decisoes.id)")

    async def _buscar(self, filtro: str, *args) -> list[dict]:
        linhas = await self.banco.fetch(
            f"SELECT id, acao, justificativa, autor, agente, substitui, momento FROM decisoes"
            f" WHERE {filtro} ORDER BY momento DESC LIMIT 20", *args)
        return [dict(l) for l in linhas]
# [/livro:ag_decisao_consultas]


# [livro:ag_decisao_consultar]
def ferramentas_decisoes(decision_store):
    """O agente pergunta ao Decision Store pela sua API (decision_store: httpx.AsyncClient)."""
    @tool
    async def decisoes_anteriores(conversa: str) -> list[dict]:
        """Consulta as decisões já tomadas nesta conversa, por agentes ou por pessoas, mais recentes primeiro."""
        return (await decision_store.get("/decisoes", params={"conversa": conversa})).json()

    @tool
    async def precedentes(situacao: str) -> list[dict]:
        """Consulta como casos parecidos foram decididos antes, com as correções das pessoas primeiro."""
        return (await decision_store.get("/decisoes/precedentes", params={"situacao": situacao})).json()
    return [decisoes_anteriores, precedentes]


def montar_agente(decision_store, ferramentas: list):
    return create_agent(model=MODELO_RACIOCINIO, response_format=Decisao,
                        tools=[*ferramentas, *ferramentas_decisoes(decision_store)],
                        system_prompt="Antes de decidir, consulte as decisões anteriores da conversa. Não contrarie "
                                      "uma decisão de uma pessoa; se discordar, peça revisão humana e explique por quê.")
# [/livro:ag_decisao_consultar]


# [livro:ag_decisao_notificar]
@dataclass(frozen=True)
class Inscricao:
    """Quem quer ser avisado, e de quê: uma entidade, um tipo de ação ou as decisões que pedem revisão."""
    destino: str                              # "agente-vendas", "console-revisao", "auditoria"
    entidade: str | None = None               # "cliente:42"
    acao: str | None = None                   # "trocar_sessao"
    so_revisao: bool = False


class Notificacoes:
    """O Decision Store avisa os interessados; o agente que decidiu não precisa saber quem são."""
    def __init__(self, inscricoes: list[Inscricao], canal):
        self.inscricoes, self.canal = inscricoes, canal  # canal: fila, webhook ou chat, conforme o destino

    async def avisar(self, r: RegistroDecisao) -> None:
        aviso = {"decisao": r.id, "acao": r.acao, "entidades": r.entidades, "autor": r.autor,
                 "revisao": r.revisao_humana}             # sem a justificativa, que pode ter dados do cliente
        for i in self.inscricoes:
            if i.so_revisao and not r.revisao_humana:
                continue
            if i.entidade and i.entidade not in r.entidades:
                continue
            if i.acao and i.acao != r.acao:
                continue
            await self.canal.enviar(i.destino, aviso)     # o detalhe é consultado no Decision Store
# [/livro:ag_decisao_notificar]
