"""A2A Server em Command-Driven: a pergunta vai à caixa de entrada do agente, com o webhook do A2A Server no replyto."""
from __future__ import annotations

import os

from agentic.protocolos.a2a_servidor import A2AServer
from comum.caixas import comando
from comum.pendente import pendente
from comum.web import Requisicao, app, resposta

SOURCE = "a2a-publico"
WEBHOOK = os.environ.get("A2A", "https://a2a.nossocinema.com.br") + "/callbacks/respostas"
caixas = pendente("caixas", "Caixas (comum.caixas) sobre o canal AMQP do A2A Server")


# [livro:cd_a2a_server]
async def encaminhar(tarefa: dict, m: dict) -> None:            # a pergunta vai à caixa do agente
    texto = " ".join(p["text"] for p in m["parts"] if p["kind"] == "text")
    pergunta = comando("PerguntaAtendimentoCliente", {"conversaId": tarefa["contextId"], "texto": texto},
                       tarefa["contextId"], SOURCE, responder_a=WEBHOOK)
    await caixas.enviar("atendimento.inbound", {**pergunta, "id": m["messageId"], "kind": "question"})

servidor = A2AServer(encaminhar)
servidor.publicar()


@app.post("/callbacks/respostas")                               # a resposta volta só a quem perguntou
async def ao_responder(req: Requisicao):
    await servidor.ao_responder(req.json())
    return resposta(204)
# [/livro:cd_a2a_server]
