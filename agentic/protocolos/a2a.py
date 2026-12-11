"""A2A: o agente de atendimento pede sugestões ao agente de Recomendação de Filmes, de outra equipe."""
from __future__ import annotations

from uuid import uuid4

try:
    from a2a.client import A2ACardResolver, ClientConfig, ClientFactory
    from a2a.server.agent_execution import AgentExecutor
    from a2a.server.apps import A2AStarletteApplication
    from a2a.server.request_handlers import DefaultRequestHandler
    from a2a.server.tasks import InMemoryTaskStore, TaskUpdater
    from a2a.types import AgentCapabilities, AgentCard, AgentSkill, DataPart, Message, Part, Role, TextPart
except ImportError:                                       # pip install -r agentic/requirements.txt
    from agentic._ausente import (A2ACardResolver, A2AStarletteApplication, AgentCapabilities, AgentCard,
                                  AgentSkill, ClientConfig, ClientFactory, DataPart, DefaultRequestHandler,
                                  InMemoryTaskStore, Message, Part, Role, TaskUpdater, TextPart)
    AgentExecutor = object


# [livro:ag_a2a_card]
CARTAO = AgentCard(                                       # publicado em /.well-known/agent-card.json
    name="Recomendação de Filmes", version="2.1.0", url="https://recomendacao.nosso-cinema/a2a/",
    description="Recomenda filmes em cartaz a partir do gosto do cliente.",
    default_input_modes=["text", "data"], default_output_modes=["data"],
    capabilities=AgentCapabilities(streaming=False),
    skills=[AgentSkill(id="recomendar-filmes", name="Recomendar filmes", tags=["filmes"],
                       description="Sugere até três filmes em cartaz, com o motivo de cada sugestão.")],
)
# [/livro:ag_a2a_card]


# [livro:ag_a2a_mensagem]
# O que o atendimento envia (message/send) ...
PEDIDO = {
    "messageId": "c0f1e2d3",               # único por mensagem: um reenvio não vira um segundo pedido
    "contextId": "conversa-7f3a",          # a conversa: liga todas as mensagens e tarefas do mesmo caso
    "role": "user",
    "parts": [
        {"kind": "text", "text": "Cliente gostou de Planeta Areia e quer algo parecido neste fim de semana."},
        {"kind": "data", "data": {         # os fatos, estruturados: o agente remoto não precisa adivinhar
            "cinema": "Paulista", "dias": ["2026-11-28", "2026-11-29"],
            "classificacao_maxima": "14", "ja_assistiu": ["Planeta Areia: Parte Dois"]}},
    ],
    "metadata": {"solicitante": "agente-atendimento@1.4", "decisao": "dec-91b2"},   # quem pede e por quê
}

# ... e o que a Recomendação devolve: uma tarefa, com a situação e o resultado
RESPOSTA = {
    "kind": "task",
    "id": "tarefa-5521",                   # para acompanhar, cancelar ou continuar a tarefa
    "contextId": "conversa-7f3a",          # a mesma conversa do pedido
    "status": {"state": "completed"},      # ou input-required, quando o agente remoto precisa perguntar
    "artifacts": [{"name": "recomendacoes", "parts": [{"kind": "data", "data": {"filmes": [
        {"sessao": 9001, "titulo": "Horizonte Vermelho", "motivo": "ficção científica épica, como Planeta Areia"},
        {"sessao": 9017, "titulo": "Areias do Tempo", "motivo": "mesmo diretor de fotografia"},
    ]}}]}],
}
# [/livro:ag_a2a_mensagem]


# [livro:ag_a2a_servidor]
class RecomendacaoExecutor(AgentExecutor):
    """Entrega cada tarefa ao agente da equipe, que continua opaco para quem pede."""
    def __init__(self, agente):
        self.agente = agente                              # o agente LangChain da Recomendação de Filmes

    async def execute(self, context, event_queue):
        tarefa = TaskUpdater(event_queue, context.task_id, context.context_id)
        resultado = await self.agente.ainvoke(            # saída estruturada: a lista de filmes com o motivo
            {"messages": [{"role": "user", "content": context.get_user_input()}]},
            {"configurable": {"thread_id": context.context_id}})            # contextId é a conversa
        await tarefa.add_artifact([Part(root=DataPart(data=resultado["structured_response"].model_dump()))],
                                  name="recomendacoes")
        await tarefa.complete()

    async def cancel(self, context, event_queue):
        raise NotImplementedError


def aplicacao(agente):
    return A2AStarletteApplication(agent_card=CARTAO, http_handler=DefaultRequestHandler(
        agent_executor=RecomendacaoExecutor(agente), task_store=InMemoryTaskStore())).build()
# [/livro:ag_a2a_servidor]


# [livro:ag_a2a_cliente]
async def pedir_recomendacao(http, conversa: str, pedido: str, fatos: dict, decisao: str) -> dict:
    cartao = await A2ACardResolver(http, "https://recomendacao.nosso-cinema/a2a/").get_agent_card()
    cliente = ClientFactory(ClientConfig(httpx_client=http)).create(cartao)
    mensagem = Message(message_id=str(uuid4()), context_id=conversa, role=Role.user,
                       parts=[Part(root=TextPart(text=pedido)), Part(root=DataPart(data=fatos))],
                       metadata={"solicitante": "agente-atendimento@1.4", "decisao": decisao})
    async for tarefa, _ in cliente.send_message(mensagem):
        return tarefa.artifacts[0].parts[0].root.data     # {"filmes": [...]}
# [/livro:ag_a2a_cliente]
