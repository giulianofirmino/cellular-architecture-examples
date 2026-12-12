"""Liveness e Readiness da Compra de Ingressos.

A readiness diz se a instância pode receber requisições: verifica o banco e o Redis e falha
enquanto a instância se desliga. A liveness só diz se o processo ainda responde, e nunca
verifica as dependências: uma queda do Redis não pode reiniciar todas as instâncias juntas.
"""
from __future__ import annotations

from comum.web import app, json, resposta

# [livro:liveness_readiness]
desligando = False
# [/livro:liveness_readiness]


def ao_desligar() -> None:
    """Chamado no SIGTERM: a readiness falha, e o load balancer para de mandar requisições."""
    global desligando
    desligando = True


def rotas(banco, redis):
    # [livro:liveness_readiness]
    @app.get("/saude/pronta")                         # readiness: pode receber requisições?
    async def pronta(req):
        if desligando:
            return resposta(503)                      # sai do load balancer antes de terminar
        try:
            await banco.execute("SELECT 1")
            await redis.ping()
        except Exception:
            return resposta(503)                      # sai do load balancer, mas não reinicia
        return json({"pronta": True})

    @app.get("/saude/viva")                           # liveness: o processo ainda responde?
    async def viva(req):
        return json({"viva": True})                   # não verifica o banco nem o Redis
    # [/livro:liveness_readiness]
