// [book:mfe_passage]
class BombCombos extends HTMLElement {
  static observedAttributes = ["showtime"];

  async attributeChangedCallback() {
    const combos = await fetch(`/concession_stand/api/combos?showtime=${this.getAttribute("showtime")}`).then((r) => r.json());
    this.innerHTML = combos.map((c) => `<button class="bomb-combo" data-id="${c.id}">${c.name} · R$ ${c.price}</button>`).join("");
    this.querySelectorAll("button").forEach((b) =>
      b.addEventListener("click", () =>
        this.dispatchEvent(new CustomEvent("bomb:combo-chosen", {
          bubbles: true, detail: { comboId: b.dataset.id } }))));
  }
}
customElements.define("bomb-combos", BombCombos);
// [/book:mfe_passage]
