"""Error Re-executor dos pagamentos (Command-Driven): devolve o comando à caixa, com atraso crescente.

Aplicação técnica, só adaptadores e a política. Quando não há mais o que tentar, marca o
comando como final: o Carrinho não o executa e responde um erro a quem pediu.
"""
from __future__ import annotations

from comum.caixas import Caixas
from comum.web import json_loads


# [livro:134a]
async def executar(canal):
    caixas = Caixas(canal)
    dlq = await canal.declare_queue("carrinho-compras.inbound.dlq", durable=True)
    async with dlq.iterator() as mensagens:
        async for m in mensagens:
            async with m.process():
                msg = json_loads(m.body)
                detalhes, original = msg["data"]["failureDetails"], msg["data"]["originalCommand"]
                tentativas = int((m.headers or {}).get("tentativas", 0)) + 1
                final = not detalhes["retryable"] or tentativas > 5
                original.setdefault("headers", {}).update({"tentativas": str(tentativas), "final": str(final).lower()})
                await caixas.enviar("carrinho-compras.inbound", original,
                                    atraso=0 if final else 2 ** tentativas)          # 2 s, 4 s, 8 s...
# [/livro:134a]
