/* plan-numbers.js — the Plan page of a plan holding numbers: its rings. */
(() => {
  "use strict";
  const shown = window.tab;
  const ups = (e) => (e.dataset.up || "").split(" ").filter(Boolean);
  function ring(k) {
    const rail = [...document.querySelectorAll("nav.nums .tab[data-up]")];
    const at = rail.find((e) => e.dataset.k === k);
    rail.forEach((e) => {
      const up = !!at && ups(at).includes(e.dataset.k),
        down = !!at && ups(e).includes(k);
      e.classList.toggle("hint", up || down);
      e.style.setProperty("--h", up ? "var(--gold)" : "var(--blue)");
    });
  }
  window.tab = (k) => {
    shown(k);
    ring(String(k));
  };
  const again = () => ring(decodeURIComponent(location.hash.slice(1)));
  live.ready(again);
  live.drawn(again);
})();
