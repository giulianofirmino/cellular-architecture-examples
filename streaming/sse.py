"""Server-Sent Events: uma resposta HTTP que não termina, e o servidor escreve um evento a cada mudança."""
from __future__ import annotations

from comum.pendente import pendente
from comum.web import Requisicao, app, json_dumps, resposta

notificacoes = pendente("notificacoes", "assinatura das notificações do cliente, desde um id (async iterator)")


# [livro:st_sse]
@app.get("/v1/notificacoes")                                 # no serviço de notificação
async def notificar(req: Requisicao):
    desde = req.headers.get("Last-Event-ID")                 # na reconexão, o navegador diz onde parou

    async def eventos():
        async for n in notificacoes.do_cliente(req.cliente_id, desde=desde):
            yield f"id: {n['id']}\nevent: {n['tipo']}\ndata: {json_dumps(n['dados'])}\n\n"
    return resposta(200, eventos(), {"Content-Type": "text/event-stream", "Cache-Control": "no-cache"})
# [/livro:st_sse]
