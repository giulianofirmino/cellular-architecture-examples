"""Spec-Driven: o agente executa, na ordem, a lista de tarefas que acompanha uma especificação."""
from __future__ import annotations

import pathlib
import re

from pydantic import BaseModel
from agentic.modelos import MODELO_RACIOCINIO

try:
    from langchain.agents import create_agent
except ImportError:
    from agentic._ausente import create_agent


# [livro:ag_spec_driven]
class Resultado(BaseModel):
    concluida: bool
    relato: str               # o que foi feito, ou por que a tarefa não pôde ser concluída


executor = create_agent(MODELO_RACIOCINIO, tools=[],    # ferramentas de salas, sessões e vendas
                        response_format=Resultado,
                        system_prompt="Execute só a tarefa pedida, seguindo a especificação. "
                                      "Não crie tarefas novas nem mude a ordem.")


async def executar(pasta: str) -> list[str]:
    spec = pathlib.Path(pasta, "spec.md").read_text()          # o que deve ser feito e os critérios de aceite
    lista = pathlib.Path(pasta, "tasks.md")                    # as tarefas, definidas antes da execução
    relatos = []
    for linha in lista.read_text().splitlines():
        if not (m := re.match(r"- \[ \] (T\d+) (.+)", linha)):
            continue                                           # tarefa já concluída em uma execução anterior
        r = await executor.ainvoke({"messages": [{"role": "user", "content":
            f"Especificação:\n{spec}\n\nTarefa {m[1]}: {m[2]}"}]})
        resultado = r["structured_response"]
        relatos.append(f"{m[1]}: {resultado.relato}")
        if not resultado.concluida:
            break                                              # para, e uma pessoa decide: a lista não muda
        lista.write_text(lista.read_text().replace(f"- [ ] {m[1]} ", f"- [x] {m[1]} "))
    return relatos
# [/livro:ag_spec_driven]
