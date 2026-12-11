"""Casos de uso do agente de atendimento (IA): conversar com o cliente e ajustar as políticas.

O histórico das conversas e as políticas ficam atrás das portas Conversas e Politicas; o modelo é
chamado por signal_driven/agentes/llm.py, com as ferramentas do agente.
"""
from __future__ import annotations

from typing import Protocol

from signal_driven.agentes.ferramentas import Ferramentas
from signal_driven.agentes.llm import conversar


class Conversas(Protocol):
    def historico(self, conversa_id: str) -> list[dict]: ...
    def registrar(self, conversa_id: str, mensagem: str, resposta: str) -> None: ...


class Politicas(Protocol):
    async def restringir(self, cpf: str) -> None: ...
    async def ajustar(self, alerta: str, dados: dict) -> None: ...


# [livro:sd_atender]
SISTEMA = ("Você atende os clientes de uma rede de cinemas. Para sugerir filmes, pergunte ao especialista "
           "em recomendação, com a cidade, a data e o cliente no contexto. Responda em português, com poucas frases.")

class Atender:
    def __init__(self, ferramentas: Ferramentas, conversas: Conversas):
        self.ferramentas, self.conversas = ferramentas, conversas

    async def executar(self, conversa_id: str, mensagem: str) -> str:
        historico = self.conversas.historico(conversa_id) + [{"role": "user", "content": mensagem}]
        texto = await conversar(SISTEMA, historico, self.ferramentas, conversa_id)   # o modelo decide se pergunta
        self.conversas.registrar(conversa_id, mensagem, texto)
        return texto                                     # a Presentation Cell exibe a resposta ao cliente
# [/livro:sd_atender]
