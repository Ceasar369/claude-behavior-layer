/* proto-read.js — a prototype page's #proto, and the step its frames show. */

/* prototype.js and studio.js both draw from here, so the two never disagree.
   It loads before either. */
window.protoRead = {
  // #proto's data laid over `into`; null when #proto cannot be read.
  read(into) {
    let got;
    try {
      got = JSON.parse(document.getElementById("proto").textContent);
    } catch (_e) {
      return null;
    }
    const D = Object.assign(into || {}, got);
    window.protoRead.sizes = D.SIZES || [];
    return D;
  },
  /* Where the walk stands, {who, step, data}: kept while WALK, each person's
     steps, still holds it, else that person's first screen, empty. `data`
     is what fills the step. */
  standing(walk, at) {
    const who = at.who in walk ? at.who : Object.keys(walk)[0],
      screens = walk[who].flatMap((s) => s.ways.flatMap((w) => w.screens));
    return who === at.who && screens.includes(at.step)
      ? at
      : { who, step: screens[0], data: "" };
  },
  /* The sizes a frame copies, #proto's SIZES, drawn by prototype-page.py:
     each {key, name, w, h, phone}. Several may be picked at once, kept on
     this device for both pages; the first is the default. */
  sizes: [],
  sizeOf(key) {
    const all = window.protoRead.sizes;
    return all.find((s) => s.key === key) || all[0];
  },
  label(key) {
    const s = window.protoRead.sizeOf(key);
    return `${s.name} · ${s.w} × ${s.h}`;
  },
  picked() {
    const keys = window.protoRead.sizes.map((s) => s.key);
    let kept = [];
    try {
      kept = JSON.parse(localStorage.getItem("proto-sizes") || "[]");
    } catch (_e) {}
    const on = keys.filter((k) => kept.includes(k));
    return on.length ? on : keys.slice(0, 1);
  },
  // A size pressed joins the picked, or leaves them; the last one stays.
  toggle(key) {
    const on = window.protoRead.picked(),
      next = on.includes(key) ? on.filter((k) => k !== key) : [...on, key];
    if (next.length) localStorage.setItem("proto-sizes", JSON.stringify(next));
  },
  // The Size menu's ticks and its word, as the picked sizes stand.
  paintSizes() {
    const on = window.protoRead.picked();
    for (const b of document.querySelectorAll("#size [data-size]")) {
      b.classList.toggle("on", on.includes(b.dataset.size));
      b.setAttribute("aria-pressed", String(on.includes(b.dataset.size)));
    }
    const now = document.getElementById("size-now");
    if (now)
      now.textContent =
        on.length === 1
          ? window.protoRead.sizeOf(on[0]).name
          : `${on.length} sizes`;
  },
  /* The zoom inside every frame, as a browser's own: the frame keeps its
     size and ratio, and its page is laid out that much narrower, drawn
     that much larger. Kept on this device; a whole page's is 1. */
  zoom() {
    const kept = Number(localStorage.getItem("proto-zoom"));
    return kept >= 0.25 && kept <= 2 ? kept : 1;
  },
  /* The Zoom menu set to PERCENT, held inside its slider's ends. With
     `near`, as the slider is dragged, a checkpoint within 3 takes it. */
  zoomTo(percent, near) {
    const { min, max } = document.getElementById("zoom-at"),
      stop = Math.round(percent / 25) * 25,
      to = near && Math.abs(percent - stop) <= 3 ? stop : percent;
    localStorage.setItem(
      "proto-zoom",
      String(Math.min(max, Math.max(min, to)) / 100),
    );
    window.protoRead.paintZoom();
  },
  paintZoom() {
    const at = Math.round(window.protoRead.zoom() * 100),
      now = document.getElementById("zoom-now");
    if (!now) return;
    now.textContent = `${at}%`;
    document.getElementById("zoom-at").value = at;
    for (const b of document.querySelectorAll("#zoom [data-zoom]"))
      b.classList.toggle("on", Number(b.dataset.zoom) === at);
  },
  // How wide a size's page is laid out, at the zoom picked.
  wideOf: (key) =>
    Math.round(window.protoRead.sizeOf(key).w / window.protoRead.zoom()),
  /* A frame's scale, its ratio always kept: the one its grip was dragged
     to, else its screen whole inside `w` by `h`. */
  dragged: {},
  scaleOf(key, w, h) {
    const s = window.protoRead.sizeOf(key);
    return window.protoRead.dragged[key] ?? Math.min(w / s.w, h / s.h);
  },
  /* A row of frames, BOXES, each its size's key in its data-size, inside
     `w` by `h`, `gap` apart. One alone fills the room, its grip in its
     corner. Several share one height, filling the width together, and
     take no grip. `refit` redraws after a drag. */
  fitRow(boxes, w, h, gap, refit) {
    const P = window.protoRead,
      one = boxes.length === 1,
      ratio = boxes.reduce((t, b) => {
        const s = P.sizeOf(b.dataset.size);
        return t + s.w / s.h;
      }, 0),
      tall = Math.min(h, (w - gap * (boxes.length - 1)) / ratio);
    for (const b of boxes) {
      const key = b.dataset.size;
      if (!one) b.querySelector(".pp-grip")?.remove();
      else if (!b.querySelector(".pp-grip")) P.grip(b, key, refit);
      P.size(b, key, one ? P.scaleOf(key, w, h) : tall / P.sizeOf(key).h);
    }
  },
  /* One frame drawn at scale `s`: its screen laid out at its own size, less
     the zoom inside, shown that much smaller or larger. Both pages draw
     every frame here, so the picker and the studio never differ. The
     page's zoom is undone inside, as WebKit applies it again within a
     frame. */
  size(box, key, s) {
    const { w, h } = window.protoRead.sizeOf(key),
      wide = window.protoRead.wideOf(key),
      z = parseFloat(document.documentElement.style.zoom) || 1;
    box.style.width = `${w * s}px`;
    box.style.height = `${h * s}px`;
    Object.assign(box.querySelector("iframe").style, {
      width: `${wide}px`,
      height: `${(h * wide) / w}px`,
      zoom: z === 1 ? "" : String(1 / z),
      transform: `scale(${(s * z * w) / wide})`,
    });
  },
  /* A frame's corner grip: dragging it scales the frame, its ratio kept; a
     double click fits it to the stage again. `refit` redraws. */
  grip(box, key, refit) {
    const g = document.createElement("span");
    g.className = "pp-grip";
    g.title = "Drag to resize. Double-click to fit.";
    g.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      g.setPointerCapture(e.pointerId);
      const { w: sw, h: sh } = window.protoRead.sizeOf(key),
        y = e.clientY,
        x = e.clientX,
        h = box.offsetHeight;
      const move = (m) => {
        const grow = Math.max(m.clientY - y, ((m.clientX - x) * sh) / sw);
        window.protoRead.dragged[key] = Math.min(
          3,
          Math.max(0.2, (h + grow) / sh),
        );
        refit();
      };
      g.addEventListener("pointermove", move);
      g.addEventListener(
        "pointerup",
        () => g.removeEventListener("pointermove", move),
        { once: true },
      );
    });
    g.addEventListener("dblclick", () => {
      window.protoRead.dragged[key] = null;
      refit();
    });
    box.append(g);
  },
};

/* A phone's frame shows no scroll bar, as a phone's own screen: the page
   scrolls, its bar hidden. Each frame is dressed as it loads, on both pages. */
document.addEventListener(
  "load",
  (e) => {
    const f = e.target,
      key = f.closest?.(".pp-fw")?.dataset.size;
    if (f.tagName !== "IFRAME" || !key || !window.protoRead.sizeOf(key).phone)
      return;
    try {
      const style = f.contentDocument.createElement("style");
      style.textContent =
        "html,body{scrollbar-width:none}::-webkit-scrollbar{display:none}";
      f.contentDocument.head.append(style);
    } catch (_e) {}
  },
  true,
);
