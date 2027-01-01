from __future__ import annotations

try:
    import socketio
except ImportError:
    from agentic import _missing as socketio

from common.pending import pending

seats = pending("seats", "use case that holds and releases a showtime's seats")


# [book:st_websocket]
sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins=["https://www.ourcinema.com.br"])
app = socketio.ASGIApp(sio)


@sio.on("enter_in_showtime")
async def enter(sid, payload):
    await sio.enter_room(sid, f"showtime:{payload['showtimeId']}")


@sio.on("hold_seat")
async def hold(sid, payload):
    ok = await seats.hold(payload["showtimeId"], payload["seat"], sid)
    if ok:
        await sio.emit("seat_occupied", {"seat": payload["seat"]},
                       room=f"showtime:{payload['showtimeId']}", skip_sid=sid)
    return {"ok": ok}
# [/book:st_websocket]
