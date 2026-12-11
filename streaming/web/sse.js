// [livro:st_sse_web]
// no navegador: o EventSource reconecta sozinho e reenvia o último id recebido
const notificacoes = new EventSource("/v1/notificacoes", { withCredentials: true });
notificacoes.addEventListener("CompraConfirmada", (e) => {
  const compra = JSON.parse(e.data);
  mostrarResumo(compra);                                     // a tela de espera dá lugar ao resumo
});
// [/livro:st_sse_web]
