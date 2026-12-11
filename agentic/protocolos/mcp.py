"""MCP com LangChain: as ferramentas do agente vêm de servidores MCP, sem integração própria."""
from __future__ import annotations

from agentic.modelos import MODELO_RACIOCINIO

try:
    from langchain.agents import create_agent
    from langchain_mcp_adapters.client import MultiServerMCPClient
except ImportError:
    from agentic._ausente import MultiServerMCPClient, create_agent


# [livro:ag_mcp]
async def montar_analista():
    cliente = MultiServerMCPClient({
        "vendas": {"transport": "streamable_http",                # servidor MCP da Vendas por Sessão
                   "url": "http://vendas-sessao.nosso-cinema/mcp"},
        "programacao": {"transport": "stdio",                     # servidor MCP local, como um processo
                        "command": "python", "args": ["-m", "programacao_mcp"]},
    })
    ferramentas = await cliente.get_tools()                       # as ferramentas que os servidores expõem
    return create_agent(model=MODELO_RACIOCINIO, tools=ferramentas,
                        system_prompt="Você responde a perguntas da gestão sobre vendas e programação.")
# [/livro:ag_mcp]
