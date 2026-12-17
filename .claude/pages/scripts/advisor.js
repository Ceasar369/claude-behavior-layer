/* advisor.js — the advisor's panel's own script, on the contract. */
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const typed = new Set();
  let sized = null;

  function place() {
    const r = $("advrows"),
      bar = $("advsb");
    if (!r || !bar) return;
    const thumb = bar.firstElementChild,
      room = r.clientHeight,
      all = r.scrollHeight;
    bar.classList.toggle("on", all > room + 1);
    if (all <= room + 1) return;
    const h = Math.max(24, (room * room) / all);
    bar.style.top = r.offsetTop + "px";
    bar.style.height = room + "px";
    thumb.style.height = h + "px";
    thumb.style.top = ((room - h) * r.scrollTop) / (all - room) + "px";
  }
  function show(open) {
    $("adv").classList.toggle("open", open);
    $("atab").setAttribute("aria-expanded", open);
    try {
      localStorage.setItem("advise-open", open ? "1" : "");
    } catch (_e) {}
  }
  // The panel, wired once it shows: as the page stands, or once 1100 draws it.
  function wire() {
    const rows = $("advrows");
    if (!$("adv") || !rows || sized) return;
    sized = new ResizeObserver(place);
    sized.observe(rows);
    let was = "1";
    try {
      was = localStorage.getItem("advise-open") ?? "1";
    } catch (_e) {}
    show(!!was);
  }

  document.addEventListener(
    "scroll",
    (e) => {
      const adv = $("adv");
      if (adv && e.target instanceof Node && adv.contains(e.target)) place();
    },
    true,
  );
  document.addEventListener("click", async (e) => {
    if (!e.target.closest || !$("adv")) return;
    if (e.target.closest("#atab"))
      return show(!$("adv").classList.contains("open"));
    const b = e.target.closest("#adv .row button[data-act]");
    if (!b || b.disabled) return;
    const nn = b.closest(".row").dataset.nn,
      how = b.dataset.act;
    const only = how === "send" && typed.has(nn) ? "return" : "";
    const got = await live.pressed(
      b,
      { act: "advise", how, nn, only },
      { word: how === "send" ? "" : "Typed", not: "Not typed" },
    );
    if (!got.ok) return;
    if (how === "type") typed.add(nn);
    else if (how === "send") typed.clear();
  });

  live.ready(wire);
  live.drawn(() => {
    wire();
    place();
  });
})();
