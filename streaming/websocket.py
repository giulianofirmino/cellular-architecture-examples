"""WebSocket com Socket.IO: uma conexão nos dois sentidos, com salas, confirmações e reconexão."""
from __future__ import annotations

try:
    import socketio
except ImportError:                                          # pip install -r streaming/requirements.txt
    from agentic import _ausente as socketio   # aceita a construção; falha só no uso

from comum.pendente import pendente

assentos = pendente("assentos", "caso de uso que segura e libera assentos de uma sessão")


# [livro:st_websocket]
sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins=["https://www.nossocinema.com.br"])
app = socketio.ASGIApp(sio)


@sio.on("entrar_na_sessao")                                  # o cliente abre o mapa de assentos
async def entrar(sid, dados):
    await sio.enter_room(sid, f"sessao:{dados['sessaoId']}")  # uma sala por sessão


@sio.on("segurar_assento")                                   # o cliente também envia, pela mesma conexão
async def segurar(sid, dados):
    ok = await assentos.segurar(dados["sessaoId"], dados["assento"], sid)
    if ok:                                                   # todos que olham a sessão veem o assento ocupado
        await sio.emit("assento_ocupado", {"assento": dados["assento"]},
                       room=f"sessao:{dados['sessaoId']}", skip_sid=sid)
    return {"ok": ok}                                        # a confirmação (ack) volta só para quem pediu
# [/livro:st_websocket]
