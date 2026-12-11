"""A chamada ao modelo, comum aos agentes: o ciclo de ferramentas, em que cada pedido do modelo vira um sinal.

O exemplo usa o SDK da Anthropic; outros provedores seguem o mesmo ciclo.
"""
from __future__ import annotations

import asyncio
import json
import os

from signal_driven.agentes.ferramentas import Ferramentas

try:
    from anthropic import AsyncAnthropic
except ImportError:
    from comum.pendente import pendente
    AsyncAnthropic = pendente("anthropic", "pip install anthropic")

# [livro:sd_llm]
MODELO = os.environ.get("LLM_MODEL", "")               # o modelo é configuração da implantação

async def conversar(sistema: str, mensagens: list[dict], ferramentas: Ferramentas,
                    conversa: str, limite: int = 8) -> str:
    """Chama o modelo com as ferramentas até ele responder sem pedir nenhuma."""
    cliente = AsyncAnthropic()                          # a chave vem de ANTHROPIC_API_KEY
    for _ in range(limite):
        resposta = await cliente.messages.create(model=MODELO, max_tokens=1024, system=sistema,
                                                 tools=ferramentas.definicoes(), messages=mensagens)
        if resposta.stop_reason != "tool_use":
            return "".join(b.text for b in resposta.content if b.type == "text")
        pedidos = [b for b in resposta.content if b.type == "tool_use"]
        # cada pedido vira um sinal, comando ou pergunta; os da mesma rodada são emitidos juntos
        retornos = await asyncio.gather(*(ferramentas.chamar(p.name, p.input, conversa) for p in pedidos))
        mensagens.append({"role": "assistant", "content": resposta.content})
        mensagens.append({"role": "user", "content": [
            {"type": "tool_result", "tool_use_id": p.id, "content": json.dumps(r, ensure_ascii=False)}
            for p, r in zip(pedidos, retornos)]})
    raise RuntimeError("o modelo não concluiu dentro do limite de chamadas")
# [/livro:sd_llm]
