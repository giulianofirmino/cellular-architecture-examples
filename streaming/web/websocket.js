// [livro:st_websocket_web]
import { io } from "socket.io-client";

const socket = io("https://tempo-real.nossocinema.com.br");  // tenta WebSocket; cai para long polling se preciso
socket.emit("entrar_na_sessao", { sessaoId: "s-0412" });
socket.on("assento_ocupado", ({ assento }) => marcarOcupado(assento));

async function escolher(assento) {
  const { ok } = await socket.emitWithAck("segurar_assento", { sessaoId: "s-0412", assento });
  if (!ok) avisar("Esse assento acabou de ser escolhido por outra pessoa.");
}
// [/livro:st_websocket_web]
