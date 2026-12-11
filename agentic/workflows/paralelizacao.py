"""Workflow de paralelização: verificações independentes ao mesmo tempo, e um passo que agrega."""
from __future__ import annotations

import asyncio

from pydantic import BaseModel
from agentic.modelos import MODELO_RAPIDO

try:
    from langchain.chat_models import init_chat_model
except ImportError:
    from agentic._ausente import init_chat_model


# [livro:ag_paralelizacao]
class Veredito(BaseModel):
    reprovada: bool
    motivo: str


verificador = init_chat_model(MODELO_RAPIDO).with_structured_output(Veredito)
CRITERIOS = {"ofensa": "tem ofensa ou discurso de ódio",
             "spoiler": "revela o final ou uma surpresa do filme",
             "spam": "é propaganda ou não fala do filme"}


async def verificar(criterio: str, avaliacao: str) -> Veredito:
    return await verificador.ainvoke(f"A avaliação {CRITERIOS[criterio]}? Avaliação: {avaliacao}")


async def moderar(avaliacao: str) -> dict:
    vereditos = await asyncio.gather(*(verificar(c, avaliacao) for c in CRITERIOS))   # ao mesmo tempo
    reprovacoes = {c: v.motivo for c, v in zip(CRITERIOS, vereditos) if v.reprovada}
    return {"publicar": not reprovacoes, "motivos": reprovacoes}    # o critério de agregação é explícito
# [/livro:ag_paralelizacao]
