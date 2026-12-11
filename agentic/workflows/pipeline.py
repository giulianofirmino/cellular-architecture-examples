"""Workflow Pipeline-Based em LangChain: prompt, modelo e parser ligados em sequência."""
from __future__ import annotations

from operator import itemgetter
from agentic.modelos import MODELO_RAPIDO

try:
    from langchain.chat_models import init_chat_model
    from langchain_core.output_parsers import StrOutputParser
    from langchain_core.prompts import ChatPromptTemplate
except ImportError:
    from agentic._ausente import ChatPromptTemplate, StrOutputParser, init_chat_model


# [livro:ag_pipeline]
modelo = init_chat_model(MODELO_RAPIDO)

resumir = (ChatPromptTemplate.from_template("Resuma o que o público elogia nestas avaliações: {avaliacoes}")
           | modelo | StrOutputParser())

divulgar = ({"resumo": resumir, "filme": itemgetter("filme")}   # a saída de um passo é a entrada do próximo
            | ChatPromptTemplate.from_template("Escreva o texto de divulgação de {filme}, destacando: {resumo}")
            | modelo | StrOutputParser())


async def texto_de_divulgacao(filme: str, avaliacoes: list[str]) -> str:
    return await divulgar.ainvoke({"filme": filme, "avaliacoes": avaliacoes})
# [/livro:ag_pipeline]
