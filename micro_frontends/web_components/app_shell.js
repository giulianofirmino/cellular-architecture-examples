// [book:mfe_routes]
const PAGES = {
  "/movies":     { team: "schedule", script: "https://schedule.ourcinema.com.br/mfe.js", tag: "prog-movies" },
  "/showtimes/":   { team: "checkout",  script: "https://checkout.ourcinema.com.br/mfe.js",  tag: "chk-showtime" },
  "/concession_stand": { team: "concession_stand",  script: "https://concession_stand.ourcinema.com.br/mfe.js",  tag: "bomb-menu" },
};

async function build(path) {
  const [prefix, page] = Object.entries(PAGES).find(([p]) => path.startsWith(p));
  await import(/* webpackIgnore: true */ page.script);
  const element = document.createElement(page.tag);
  element.setAttribute("path", path.slice(prefix.length));
  document.querySelector("#page").replaceChildren(element);
}

window.addEventListener("popstate", () => build(location.pathname));
build(location.pathname);
// [/book:mfe_routes]
