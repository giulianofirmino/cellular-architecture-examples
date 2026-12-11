"""LangChain: as ações remotas viram pausas por um middleware, sem mudar a definição do agente."""
from __future__ import annotations

import json
from agentic.modelos import MODELO_RACIOCINIO

try:
    from langchain.agents import create_agent
    from langchain.agents.middleware import AgentMiddleware
    from langchain.messages import ToolMessage
    from langchain_core.tools import StructuredTool
    from langgraph.types import interrupt
except ImportError:                                       # pip install -r agentic/requirements.txt
    from agentic._ausente import Ausente, StructuredTool, ToolMessage, create_agent, interrupt
    AgentMiddleware = object


# [livro:ad_middleware]
class AcoesRemotas(AgentMiddleware):
    """Troca a execução das ferramentas remotas pela pausa; as consultas locais seguem normais."""

    def __init__(self, remotas: set[str]):
        super().__init__()
        self.remotas = remotas

    async def awrap_tool_call(self, request, handler):
        chamada = request.tool_call
        if chamada["name"] not in self.remotas:
            return await handler(request)
        resultado = interrupt({"acao": chamada["name"], "entrada": chamada["args"]})   # a retomada traz o resultado
        return ToolMessage(content=json.dumps(resultado, ensure_ascii=False), tool_call_id=chamada["id"])


def ferramentas_dos_contratos(contratos: list[dict]) -> list:
    """Uma ferramenta por ação descrita no contrato; o corpo nunca roda, porque o middleware pausa antes."""
    def sem_corpo(**_):
        raise RuntimeError("ação remota: o middleware AcoesRemotas deveria ter pausado o agente")
    return [StructuredTool.from_function(func=sem_corpo, name=c["name"], description=c["description"],
                                         args_schema=c["input_schema"]) for c in contratos]


def montar(contratos: list[dict], consultas: list, memoria):
    remotas = ferramentas_dos_contratos(contratos)
    return create_agent(model=MODELO_RACIOCINIO, tools=[*consultas, *remotas], checkpointer=memoria,
                        middleware=[AcoesRemotas({c["name"] for c in contratos})],
                        system_prompt="Você atende os clientes do Nosso Cinema, em português e com poucas frases.")
# [/livro:ad_middleware]
