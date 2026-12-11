"""CrewAI: um Flow por conversa, com o estado persistido; as ações remotas ficam entre um passo e outro."""
from __future__ import annotations

from pydantic import BaseModel
from agentic.modelos import MODELO_RACIOCINIO, para_litellm

try:
    from crewai import Agent, Crew, Task
    from crewai.flow.flow import Flow, start
    from crewai.flow.persistence import persist
except ImportError:                                       # pip install -r agentic/requirements.txt
    from agentic._ausente import Agent, Crew, Task
    Flow = type("Flow", (), {"__class_getitem__": classmethod(lambda c, _: c)})
    persist = start = lambda *a, **k: (lambda f: f)

LLM = para_litellm(MODELO_RACIOCINIO)


# [livro:ad_crewai]
class Plano(BaseModel):
    acao: str | None = None                               # a ação remota a pedir, se houver
    entrada: dict = {}
    resposta: str | None = None                           # ou a resposta direta ao cliente


class Conversa(BaseModel):
    id: str = ""                                          # o id do Flow é a conversa: restaura o estado salvo
    pergunta: str = ""
    aguardando: str | None = None                         # a correlação da ação pedida
    resultado: dict | None = None


atendente = Agent(llm=LLM, role="Atendente do Nosso Cinema", goal="Resolver o pedido do cliente",
                  backstory="Conhece as políticas de troca e sabe quando pedir uma troca de sessão.")

def planejar(pergunta: str, resultado: dict | None) -> Plano:
    tarefa = Task(description=f"Pedido: {pergunta}\nResultado da última ação: {resultado}",
                  expected_output="A próxima ação ou a resposta ao cliente.", agent=atendente, output_pydantic=Plano)
    return Crew(agents=[atendente], tasks=[tarefa]).kickoff().pydantic


@persist()                                                # o estado é salvo a cada passo do Flow
class AtendimentoFlow(Flow[Conversa]):
    def __init__(self, saida, **kw):
        super().__init__(**kw)
        self.saida = saida

    @start()                                              # cada mensagem executa o Flow a partir do estado salvo
    async def planejar(self):
        plano = planejar(self.state.pergunta, self.state.resultado)
        if plano.acao:                                    # pede a ação e termina; o resultado reabre o Flow
            self.state.aguardando = f"{self.state.id}:{plano.acao}"
            await self.saida.acao(plano.acao, plano.entrada, self.state.aguardando)
        else:
            self.state.aguardando = None
            await self.saida.resposta(self.state.id, plano.resposta)


async def ao_receber(msg: dict, saida) -> None:
    """Pergunta abre o Flow da conversa; o resultado da ação reabre o mesmo Flow, pelo id."""
    if msg["kind"] == "question":
        entrada = {"id": msg["correlationid"], "pergunta": msg["data"]["texto"], "resultado": None}
    else:
        entrada = {"id": msg["correlationid"].rpartition(":")[0], "resultado": {"tipo": msg["type"], **msg["data"]}}
    await AtendimentoFlow(saida).kickoff_async(inputs=entrada)
# [/livro:ad_crewai]
