"""Padrão reativo: uma entrada, uma chamada ao modelo, uma resposta. Sem ciclo e sem ferramentas."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel
from agentic.modelos import MODELO_RAPIDO

try:
    from langchain.chat_models import init_chat_model
except ImportError:
    from agentic._ausente import init_chat_model


# [livro:ag_reativo]
class Classificacao(BaseModel):
    sentimento: Literal["positivo", "neutro", "negativo"]
    spoiler: bool                      # revela o enredo: vai para trás de um aviso


modelo = init_chat_model(MODELO_RAPIDO).with_structured_output(Classificacao)


async def classificar(avaliacao: str) -> Classificacao:
    """Cada avaliação de filme recebida é classificada na hora: estímulo e resposta, sem memória."""
    return await modelo.ainvoke([
        {"role": "system", "content": "Classifique o sentimento da avaliação de filme e diga se ela revela o enredo."},
        {"role": "user", "content": avaliacao}])
# [/livro:ag_reativo]
