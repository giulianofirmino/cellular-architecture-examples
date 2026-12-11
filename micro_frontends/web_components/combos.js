// [livro:mfe_trecho]
// equipe Bomboniere: um trecho que outras páginas usam; o contrato é a tag, os atributos e os eventos
class BombCombos extends HTMLElement {
  static observedAttributes = ["sessao"];                            // o que a página passa para baixo

  async attributeChangedCallback() {
    const combos = await fetch(`/bomboniere/api/combos?sessao=${this.getAttribute("sessao")}`).then((r) => r.json());
    this.innerHTML = combos.map((c) => `<button class="bomb-combo" data-id="${c.id}">${c.nome} · R$ ${c.preco}</button>`).join("");
    this.querySelectorAll("button").forEach((b) =>
      b.addEventListener("click", () =>
        this.dispatchEvent(new CustomEvent("bomb:combo-escolhido", {        // o que sobe, com o prefixo da equipe
          bubbles: true, detail: { comboId: b.dataset.id } }))));
  }
}
customElements.define("bomb-combos", BombCombos);                    // o prefixo diz de quem é o componente
// [/livro:mfe_trecho]
