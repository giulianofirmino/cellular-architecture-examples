"""Nomes dos modelos usados nos exemplos: configuração, e não código.

Os papéis ficam no código (rápido, raciocínio, planejamento); o nome de cada modelo vem do ambiente,
para que trocar de fornecedor ou de versão não exija mudar nenhum agente.
"""
import os

MODELO_RAPIDO = os.environ.get("MODELO_RAPIDO", "anthropic:claude-haiku-5-5")              # classificação, rotas, respostas curtas
MODELO_RACIOCINIO = os.environ.get("MODELO_RACIOCINIO", "anthropic:claude-sonnet-5-5")    # ferramentas, decisões, revisão
MODELO_PLANEJAMENTO = os.environ.get("MODELO_PLANEJAMENTO", "anthropic:claude-opus-5-5")  # planos e tarefas longas


def sem_provedor(modelo: str) -> str:
    """Para clientes que recebem só o nome do modelo (LlamaIndex, AutoGen)."""
    return modelo.split(":", 1)[-1]


def para_litellm(modelo: str) -> str:
    """Para clientes baseados em LiteLLM (CrewAI), que usam provedor/modelo."""
    return modelo.replace(":", "/", 1)
