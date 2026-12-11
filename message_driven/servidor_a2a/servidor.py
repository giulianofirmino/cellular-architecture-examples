"""A2A Server em Message-Driven: a pergunta sai pelo canal de saída do A2A Server, e a resposta chega ao de entrada."""
from __future__ import annotations

from agentic.protocolos.a2a_servidor import A2AServer
from comum.canais import consumir, publicar


# [livro:md_a2a_server]
async def encaminhar(tarefa: dict, m: dict) -> None:            # sem destino: um Router leva ao agente
    texto = " ".join(p["text"] for p in m["parts"] if p["kind"] == "text")
    await publicar("a2a.outbound", {"id": m["messageId"], "kind": "question", "type": "PerguntaAtendimentoCliente",
                                    "correlationid": tarefa["contextId"],
                                    "data": {"conversaId": tarefa["contextId"], "texto": texto}})

servidor = A2AServer(encaminhar)
servidor.publicar()


@consumir("a2a.inbound")                                        # a resposta, a pergunta de volta ou o erro
async def ao_receber(msg):
    await servidor.ao_responder(msg)
# [/livro:md_a2a_server]
