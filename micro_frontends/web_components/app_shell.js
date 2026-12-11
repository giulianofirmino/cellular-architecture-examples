// [livro:mfe_rotas]
// app shell: cada rota é uma página inteira de um micro frontend, e o shell só escolhe qual montar
const PAGINAS = {
  "/filmes":     { equipe: "programacao", script: "https://programacao.nossocinema.com.br/mfe.js", tag: "prog-filmes" },
  "/sessoes/":   { equipe: "checkout",  script: "https://checkout.nossocinema.com.br/mfe.js",  tag: "chk-sessao" },
  "/bomboniere": { equipe: "bomboniere",  script: "https://bomboniere.nossocinema.com.br/mfe.js",  tag: "bomb-cardapio" },
};

async function montar(caminho) {
  const [prefixo, pagina] = Object.entries(PAGINAS).find(([p]) => caminho.startsWith(p));
  await import(/* webpackIgnore: true */ pagina.script);           // cada equipe publica o seu script
  const elemento = document.createElement(pagina.tag);
  elemento.setAttribute("caminho", caminho.slice(prefixo.length));  // a URL é o contrato entre as páginas
  document.querySelector("#pagina").replaceChildren(elemento);       // cabeçalho e menu continuam do shell
}

window.addEventListener("popstate", () => montar(location.pathname));
montar(location.pathname);
// [/livro:mfe_rotas]
