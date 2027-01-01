// [book:st_websocket_web]
import { io } from "socket.io-client";

const socket = io("https://time-real.ourcinema.com.br");
socket.emit("enter_in_showtime", { showtimeId: "s-0412" });
socket.on("seat_occupied", ({ seat }) => markOccupied(seat));

async function choose(seat) {
  const { ok } = await socket.emitWithAck("hold_seat", { showtimeId: "s-0412", seat });
  if (!ok) warn("That seat has just been chosen by someone else.");
}
// [/book:st_websocket_web]
