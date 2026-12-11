"""Multiagente com CrewAI: a equipe que prepara o lançamento de um filme, sob um gerente."""
from __future__ import annotations

from agentic.modelos import MODELO_RACIOCINIO, para_litellm

try:
    from crewai import Agent, Crew, Process, Task
    from crewai.tools import tool
except ImportError:
    from agentic._ausente import Agent, Crew, Process, Task, tool


@tool("Vendas por sessão")
def vendas_por_sessao(filme: str) -> str:
    """Consulta o produto de dados Vendas por Sessão de filmes parecidos."""
    return "..."                                              # a consulta ao produto de dados


# [livro:ag_crew]
LLM = para_litellm(MODELO_RACIOCINIO)

analista = Agent(llm=LLM, role="Analista de público",
                 goal="Descobrir para quem o filme {filme} deve ser oferecido",
                 backstory="Conhece o histórico de vendas do Nosso Cinema e o perfil de cada praça.",
                 tools=[vendas_por_sessao])
programador = Agent(llm=LLM, role="Programador de sessões",
                    goal="Propor salas e horários para a estreia de {filme}",
                    backstory="Equilibra a ocupação das salas e o tempo de limpeza entre as sessões.")
redator = Agent(llm=LLM, role="Redator", goal="Escrever a campanha de lançamento de {filme}",
                backstory="Escreve para o site e para o aplicativo, no tom do Nosso Cinema.")

publico = Task(description="Analise o público provável de {filme}.",
               expected_output="Três perfis de público, com a praça e o horário de cada um.")
sessoes = Task(description="Proponha a grade de sessões da estreia de {filme}.",
               expected_output="Uma tabela com cinema, sala, dia e horário.", context=[publico])
campanha = Task(description="Escreva a campanha de lançamento de {filme}.",
                expected_output="Um texto para o site e uma notificação para o aplicativo.",
                context=[publico, sessoes])

lancamento = Crew(agents=[analista, programador, redator], tasks=[publico, sessoes, campanha],
                  process=Process.hierarchical,               # um gerente distribui as tarefas e revisa
                  manager_llm=LLM, planning=True)

def preparar_lancamento(filme: str) -> str:
    return lancamento.kickoff(inputs={"filme": filme}).raw
# [/livro:ag_crew]
