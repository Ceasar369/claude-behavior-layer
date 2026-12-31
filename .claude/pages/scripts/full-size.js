/* full-size.js — a prototype's page alone, filling its window at 100%, and the pill that switches its looks. */
(() => {
  const pages = [...document.querySelectorAll("iframe")],
    pill = document.getElementById("pill"),
    picks = [...pill.querySelectorAll("[data-at]")];
  let at = 0;

  // The page in view loads first. The other waits for it, so a switch later shows no white.
  // The window's own load, never the frame's: a fast page is loaded before this script runs.
  addEventListener("load", () => {
    for (const f of pages.slice(1)) f.src ||= f.dataset.src;
  });

  // A page scrolls itself, or a part inside it: each scrolled part is found again by its place.
  const placeOf = (e) =>
    e.parentElement
      ? [...placeOf(e.parentElement), [...e.parentElement.children].indexOf(e)]
      : [];
  function follow(from, to) {
    if (!from || !to) return;
    for (const e of from.querySelectorAll("*")) {
      if (!e.scrollTop) continue;
      const same = placeOf(e).reduce(
        (node, i) => node?.children[i],
        to.documentElement,
      );
      if (same) same.scrollTop = e.scrollTop;
    }
  }
  function show(next) {
    if (next === at || !pages[next]) return;
    follow(pages[at].contentDocument, pages[next].contentDocument);
    at = next;
    pages.forEach((f, i) => {
      f.classList.toggle("on", i === at);
    });
    picks.forEach((b, i) => {
      b.setAttribute("aria-pressed", String(i === at));
    });
    document.title = picks[at].textContent;
  }
  // A browser closes only a tab a press opened. Any other goes to the Prototype tab.
  function back() {
    window.close();
    location.href = pill.dataset.back;
  }

  function key(e) {
    if (e.ctrlKey || e.metaKey || e.altKey || e.isComposing) return;
    // A field in the page keeps its own typing.
    if (e.target.closest?.("input, textarea, select, [contenteditable]"))
      return;
    if (e.key === "Escape") back();
    else if (/^[1-9]$/.test(e.key) && pages[e.key - 1]) show(e.key - 1);
    else return;
    e.preventDefault();
  }
  addEventListener("keydown", key);
  // A press on a page leaves the keys with it.
  for (const f of pages) {
    const hear = () => f.contentWindow?.addEventListener("keydown", key);
    f.addEventListener("load", hear);
    hear();
  }

  // A link in a drawing, by its src/links.ts: it opens a step in each look, or leads to a page not drawn.
  addEventListener("message", (e) => {
    if (
      e.origin !== location.origin ||
      !pages.some((f) => f.contentWindow === e.source)
    )
      return;
    if (e.data?.proto === "said") alert(e.data.words);
    if (e.data?.proto !== "open") return;
    for (const f of pages) {
      const to = new URL(f.src || f.dataset.src, location.href);
      to.searchParams.set("step", e.data.step);
      f.src = to;
    }
  });

  let drag = null,
    dragged = false;
  function place(x, y) {
    const within = (v, most) => `${Math.max(0, Math.min(v, most))}px`;
    Object.assign(pill.style, {
      left: within(x, innerWidth - pill.offsetWidth),
      top: within(y, innerHeight - pill.offsetHeight),
      right: "auto",
      bottom: "auto",
      transform: "none",
    });
  }
  pill.addEventListener("pointerdown", (e) => {
    if (e.button || !e.isPrimary) return;
    const { left, top } = pill.getBoundingClientRect();
    dragged = false;
    drag = { x: e.clientX, y: e.clientY, left, top };
    e.target.setPointerCapture(e.pointerId);
  });
  pill.addEventListener("pointermove", (e) => {
    if (!drag) return;
    const dx = e.clientX - drag.x,
      dy = e.clientY - drag.y;
    // A press may tremble.
    if (!dragged && Math.hypot(dx, dy) < 4) return;
    dragged = true;
    place(drag.left + dx, drag.top + dy);
  });
  pill.addEventListener("lostpointercapture", () => {
    drag = null;
  });
  addEventListener("resize", () => {
    if (pill.style.left) place(pill.offsetLeft, pill.offsetTop);
  });
  pill.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    // A drag ending on a button presses nothing; a key's press is no drag.
    if (!b || (dragged && e.detail)) return;
    if (b.id === "back") back();
    else show(picks.indexOf(b));
  });
})();
