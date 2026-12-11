"""A2A Server em Event-Driven: a pergunta é uma chamada ao agente, e a resposta chega pelo tópico de saída dele."""
from __future__ import annotations

import os

from agentic.protocolos.a2a_servidor import A2AServer
from comum.canais import consumir
from comum.web import http

AGENTE = os.environ.get("AGENTE", "http://agente-atendimento")


# [livro:ed_a2a_server]
async def encaminhar(tarefa: dict, m: dict) -> None:            # a pergunta: uma chamada, aceita com 202
    texto = " ".join(p["text"] for p in m["parts"] if p["kind"] == "text")
    await http.post(f"{AGENTE}/conversas/perguntas", json={"conversaId": tarefa["contextId"], "texto": texto},
                    headers={"Idempotency-Key": m["messageId"]})   # um reenvio não vira outra pergunta

servidor = A2AServer(encaminhar)
servidor.publicar()


@consumir("atendimento.outbound")                               # a resposta do agente, pela conversa
async def ao_receber(msg):
    await servidor.ao_responder(msg)
# [/livro:ed_a2a_server]
