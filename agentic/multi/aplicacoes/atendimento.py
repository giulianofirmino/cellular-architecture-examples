"""Aplicação do atendimento: o supervisor chama, pela rede, agentes que estão em outras aplicações."""
from __future__ import annotations

try:
    from langchain.agents import create_agent
    from langchain.tools import ToolRuntime, tool
except ImportError:
    from agentic._ausente import ToolRuntime, create_agent, tool

from comum.web import http
from agentic.modelos import MODELO_RACIOCINIO

VENDAS = "http://agente-vendas.nosso-cinema"
RECOMENDACAO = "http://agente-recomendacao.nosso-cinema"


# [livro:ag_multiapp_atendimento]
async def agente_remoto(url: str):
    """Um agente de outra aplicação, descoberto pelo cartão e visto pelo supervisor como uma ferramenta."""
    cartao = (await http.get(f"{url}/.well-known/agent-card.json")).json()
    habilidade = cartao["skills"][0]

    @tool(habilidade["id"].replace("-", "_"), description=habilidade["description"])
    async def chamar(pedido: str, runtime: ToolRuntime) -> str:
        conversa = runtime.config["configurable"]["thread_id"]           # a mesma conversa nas duas pontas
        r = await http.post(cartao["url"], json={"conversa_id": conversa, "texto": pedido}, timeout=60)
        return r.json()["texto"]
    return chamar


async def montar_supervisor():
    return create_agent(
        model=MODELO_RACIOCINIO,
        tools=[await agente_remoto(VENDAS), await agente_remoto(RECOMENDACAO)],   # o que cada um faz vem do cartão
        system_prompt="Você coordena o atendimento do Nosso Cinema: entenda o pedido, delegue cada parte "
                      "ao especialista certo e junte as respostas em uma só, curta.")
# [/livro:ag_multiapp_atendimento]
