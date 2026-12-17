/* charts.js — the charts the pages on the contract share, drawn from a ```mermaid fence. */
const STD = {
  you: "fill:#3b2226,stroke:#f87171,stroke-width:2px,color:#e6e8ee",
  session: "fill:#1e2b40,stroke:#60a5fa,stroke-width:2px,color:#e6e8ee",
  done: "fill:#1b3326,stroke:#4ade80,stroke-width:2px,color:#e6e8ee",
  today: "fill:#1a1d26,stroke:#4b5162,stroke-width:1px,color:#8b91a3",
  assumed:
    "fill:#2a2414,stroke:#fbbf24,stroke-width:2px,stroke-dasharray:5 3,color:#e6e8ee",
  none: "fill:#14161c,stroke:#4b5162,stroke-width:1px,stroke-dasharray:5 3,color:#6b7180",
};
const WORD = {
  you: "You act",
  session: "A session or tool acts",
  done: "Settled",
  today: "Unchanged",
  assumed: "Assumed",
  none: "Not drawn",
};
const HUE = {
  you: "red",
  session: "blue",
  done: "green",
  today: "grey",
  assumed: "gold",
  none: "grey",
};
const DASHED = ["assumed", "none"];
const flow = (src) => /^\s*(flowchart|graph)\b/.test(src);
const standard = (src) =>
  flow(src)
    ? src +
      "\n" +
      Object.entries(STD)
        .map(([k, v]) => `classDef ${k} ${v}`)
        .join("\n")
    : src;
/* A box written as a markdown label, ["`…`"], one line each, reads in parts
   ruled apart, as chart-boxes g1 v1 locked it: its step, bold; then each
   person and what they see, "Member 1: …", the person bold; then "Result: …".
   A rule line runs between the parts. A box of one part stays plain. A
   trouble is the same box in double bars, [["`…`"]]. A box written as
   today's ["…<br/>…"] draws as it always did. */
const RULE = "──────────────────";
const WHO = /^([^:`*]{1,40}):\s+(.+)$/;
function parts(text) {
  const ls = text
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean);
  if (!ls.length) return text;
  const result = ls.filter((l) => /^result:/i.test(l)),
    people = ls.slice(1).filter((l) => !/^result:/i.test(l));
  const bold = (l) => {
    const m = l.match(WHO);
    return m ? `**${m[1]}:** ${m[2]}` : l;
  };
  return [
    `**${ls[0]}**`,
    ...(people.length ? [RULE, ...people.map(bold)] : []),
    ...(result.length ? [RULE, ...result.map(bold)] : []),
  ].join("\n");
}
/* Mermaid ends a markdown label at its first backtick, and refuses the
   chart: the code marks inside one go. */
const LABEL = /"`([\s\S]*?)`"/g;
const unticked = (src) =>
  src.replace(LABEL, (all, text) => `"\`${text.replace(/`/g, "")}\`"`);
const BOX = /(\[\[?)"`([\s\S]*?)`"(\]\]?)/g;
const boxed = (src) => /\[\[?"`/.test(src);
/* One line of a box stays whole up to 480 pixels, never wrapped at 200. */
const WIDE = '%%{init: {"flowchart": {"wrappingWidth": 480}}}%%\n';
const ruled = (src) =>
  flow(src) && boxed(src)
    ? WIDE +
      src.replace(BOX, (all, o, text, c) => `${o}"\`${parts(text)}\`"${c}`)
    : src;
/* A chart's line "%% green: Paid outcome" names what that mark means in
   it. A mark with no word, page's or chart's, stays out of its legend. A
   hue is a shell colour's name, or a colour itself. */
function legend(src) {
  if (!flow(src)) return "";
  const said = Object.fromEntries(
    [...src.matchAll(/^\s*%%\s*(\w+):\s*(.+?)\s*$/gm)].map((m) => [m[1], m[2]]),
  );
  const used = Object.keys(STD)
    .filter((k) => new RegExp(`:::${k}\\b`).test(src) && (said[k] || WORD[k]))
    .map(
      (k) =>
        `<span class="lg"><i class="sw${DASHED.includes(k) ? " dash" : ""}" style="--c:${
          HUE[k].startsWith("#") ? HUE[k] : `var(--${HUE[k]})`
        }"></i>${(said[k] || WORD[k])
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")}</span>`,
    );
  if (/\w\{/.test(src))
    used.push('<span class="lg"><i class="sh dia"></i>A condition</span>');
  if (/\w\[\[/.test(src))
    used.push('<span class="lg"><i class="sh bars"></i>A trouble</span>');
  if (/\[\(/.test(src))
    used.push('<span class="lg"><i class="sh cyl"></i>A file</span>');
  if (/-->/.test(src))
    used.push('<span class="lg"><i class="ar"></i>Then</span>');
  if (/-\.->|-\.\s/.test(src))
    used.push('<span class="lg"><i class="ar dash"></i>Reads</span>');
  return used.length ? `<div class="legend">${used.join("")}</div>` : "";
}

/* Mermaid loads only when a chart waits. Offline, a chart stays its source.
   Every chart draws left to right, whatever way it was written, and top to
   bottom on my phone, whose width shrank one past reading. Its strip
   flips it, and back. The browser draws both ways, so a
   flip costs the session nothing. A label is SVG text, never HTML: WebKit
   measures HTML in a chart at the page's zoom, so zoomed in, a long label
   never wrapped, and its box cut it off. A chart Mermaid cannot draw
   throws, and leaves nothing on the page: no error box of Mermaid's own. */
let M = null;
const mermaid = () =>
  (M =
    M ||
    import("https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.esm.min.mjs")
      .then((x) => {
        const m = x.default;
        m.initialize({
          startOnLoad: false,
          suppressErrorRendering: true,
          htmlLabels: false,
          theme: "dark",
          fontFamily: "ui-monospace, Menlo, monospace",
          flowchart: { padding: 12 },
          themeVariables: {
            background: "#161922",
            primaryColor: "#1d212c",
            primaryBorderColor: "#8b91a3",
            primaryTextColor: "#e6e8ee",
            lineColor: "#8b91a3",
            fontSize: "13px",
          },
        });
        return m;
      })
      .catch((e) => {
        M = null;
        throw e;
      }));
/* A flowchart holding the line %% elk is placed by ELK, which keeps arrows
   from crossing. It loads only when such a chart waits. */
const ELK = /^\s*%%\s*elk\s*$/m;
let E = null;
const elk = (m) =>
  (E =
    E ||
    import(
      "https://cdn.jsdelivr.net/npm/@mermaid-js/layout-elk@0/dist/mermaid-layout-elk.esm.min.mjs"
    )
      .then((x) => {
        m.registerLayoutLoaders(x.default);
        return m;
      })
      .catch((e) => {
        E = null;
        throw e;
      }));
const orient = (src, dir) => {
  const ls = src.split("\n"),
    first = ls.findIndex((l) => l.trim());
  return ls
    .map((l, i) =>
      i === first
        ? l.replace(
            /^(\s*)(?:flowchart|graph)\b(?:\s+(?:TB|TD|BT|LR|RL)\b)?/,
            "$1flowchart " + dir,
          )
        : l.replace(
            /^(\s*)direction\s+(?:TB|TD|BT|LR|RL)\b/,
            "$1direction " + dir,
          ),
    )
    .join("\n");
};

/* Each chart draws once per direction, one render at a time. A flip is kept
   by its source, so a redraw of the page keeps it. */
const SVG = {},
  DIR = {};
const OPENS = matchMedia("(hover: none) and (pointer: coarse)").matches
  ? "TB"
  : "LR";
let queue = Promise.resolve(),
  ids = 0;
function svgOf(src, dir) {
  const key = dir + "\n" + src;
  const placed = ELK.test(src);
  if (!SVG[key])
    SVG[key] = queue = queue
      .catch(() => {})
      .then(mermaid)
      .then((m) => (placed ? elk(m) : m))
      .then((m) =>
        m.render(
          "mmd" + ids++,
          (placed ? "---\nconfig:\n  layout: elk\n---\n" : "") + fed(src, dir),
        ),
      )
      .then((r) => r.svg);
  // A failed draw is not kept: a cut answer once must not fail the chart for the page's life.
  SVG[key].catch(() => {
    delete SVG[key];
  });
  return SVG[key];
}
/* What Mermaid is given. The colours come first: ruled() opens the source
   with a line of its own, and standard() then reads no flowchart. */
const fed = (src, dir) => ruled(unticked(standard(orient(src, dir))));
/* A page in a hidden frame has no width, so Mermaid measures nothing and
   fails. Its charts wait, and draw once the frame shows and resizes.

   1100 drew the source, a pre.mmd, and it stays where 1100 put it, hidden:
   its chart stands right after it. So a change to the source lands on the
   pre, and its chart is drawn again from it. A chart whose source left
   the page goes with it. A source Mermaid could not draw shows as text,
   and is tried again once it changes.

   Calls at once draw one after another, so each resolves only once every
   chart it found is drawn: a page lands under its charts then. */
const CHARTED = new WeakMap();
let drawing = Promise.resolve();
const charts = () => (drawing = drawing.then(drawCharts, drawCharts));
async function drawCharts() {
  if (!innerWidth) return;
  for (const d of [...document.querySelectorAll("#items .chart")]) {
    const el = d.chart && d.chart.pre;
    if (!el || (el.isConnected && el.textContent === d.chart.src)) continue;
    d.remove();
    CHARTED.delete(el);
    el.hidden = false;
  }
  for (const el of document.querySelectorAll("#items pre.pre")) {
    if (CHARTED.has(el) && CHARTED.get(el) !== el.textContent) {
      CHARTED.delete(el);
      el.className = "mmd";
    }
  }
  for (const el of [...document.querySelectorAll("pre.mmd")]) {
    if (CHARTED.has(el)) continue;
    const src = el.textContent;
    CHARTED.set(el, src);
    let svg;
    try {
      svg = await svgOf(src, DIR[src] || OPENS);
    } catch {
      el.className = "pre";
      continue;
    }
    if (!el.isConnected || el.textContent !== src) {
      CHARTED.delete(el);
      continue;
    }
    const d = chart(src, svg);
    d.chart.pre = el;
    el.hidden = true;
    el.after(d);
    measure(d.chart);
  }
}

/* A chart is a frame: its strip, then a window it zooms and pans inside,
   then its legend. At Fit a chart shows at its own size, 100%, centred.
   One wider than the window shrinks to its width, so it never scrolls
   sideways. A chart is never stretched past 100%. A tall chart runs down,
   and the page scrolls past it. The window is as tall as the fitted chart,
   so the page never moves when the chart zooms.
   − shrinks it below Fit, down to a quarter, and the window shrinks with
   it, centred. Its bottom edge drags both ways: the window grows or
   shrinks, and the chart zooms with it, its top held still. Fit brings
   both back.
   A chart inside a .fill box takes the room the box has left instead,
   both ways: the window fills it, and the chart fits inside, whole. */
const FIT = { k: 1, x: 0, y: 0 },
  MAX = 6,
  MIN = 1 / 4;
/* explanation.js sets and reads READ, to pick a chart's direction. */
// biome-ignore lint/correctness/noUnusedVariables: explanation.js's, which sets it.
// biome-ignore lint/style/useConst: explanation.js sets it.
let READ = 0;
const FLIP = { TB: ["LR", "↔ Horizontal"], LR: ["TB", "↕ Vertical"] };
const atFit = (v) => v.k === 1 && v.x === 0 && v.y === 0;
const home = (f) => (f ? Math.max(0, (f.vw - f.w) / 2) : 0);
/* The window's height: the fitted chart's, less once it shrinks below Fit,
   or more once its edge is dragged, or its .fill box's room. */
const tall = (c) =>
  Math.max(c.tall || 0, c.room || 0, c.fit.h * Math.min(1, c.view.k));
/* How many of the screen's pixels one of the window's own takes: home's
   zoom of the whole page. A pointer and a box's rectangle are the screen's;
   the chart's sizes and moves are the window's own, so each is divided. */
const scaleOf = (c) => {
  const p = c.el.querySelector(".cv");
  return p.offsetWidth ? p.getBoundingClientRect().width / p.offsetWidth : 1;
};
function chart(src, svg) {
  const d = document.createElement("div");
  d.className = "chart";
  d.innerHTML =
    '<div class="cf"><div class="strip">' +
    ZOOM_TOOLS +
    (flow(src)
      ? '<button class="flip" onmousedown="event.preventDefault()"></button>'
      : "") +
    '<span class="tip"></span></div><div class="cv"><div class="cz"></div>' +
    '<div class="sb x"><i></i></div><div class="sb y"><i></i></div></div>' +
    '<div class="grip" title="Drag down to make the chart bigger"></div></div>' +
    legend(src);
  const c = { el: d, src, dir: DIR[src] || OPENS };
  d.chart = c;
  put(c, svg);
  wire(c);
  return d;
}
function put(c, svg) {
  const z = c.el.querySelector(".cz");
  z.innerHTML = svg;
  /* Mermaid caps its SVG at its natural width. The fit sets its size instead. */
  z.querySelector("svg").style.maxWidth = "none";
  const box = z.querySelector("svg").viewBox.baseVal;
  c.nat =
    box && box.width ? { w: box.width, h: box.height } : { w: 400, h: 300 };
  c.view = { ...FIT };
  c.fit = null;
  c.tall = 0;
  measure(c);
}
/* A chart with no width yet measures nothing. It measures once it has one. */
function measure(c) {
  const p = c.el.querySelector(".cv");
  if (c.el.isConnected && p.clientWidth) {
    const box = c.el.closest(".fill"),
      lg = c.el.querySelector(".legend");
    // The room under the window's top, less the grip and the legend under it.
    c.room = box
      ? Math.max(
          0,
          box.getBoundingClientRect().bottom -
            p.getBoundingClientRect().top -
            10 -
            (lg ? lg.offsetHeight + 12 : 0),
        ) / scaleOf(c)
      : 0;
    const vw = p.clientWidth,
      s = Math.min(1, vw / c.nat.w, c.room ? c.room / c.nat.h : 1);
    c.fit = { s, w: c.nat.w * s, h: c.nat.h * s, vw };
    c.view = clampView(c, c.view);
  }
  repaint(c);
}
function repaint(c) {
  const d = c.el,
    f = c.fit,
    v = c.view,
    away = v.k > 1,
    b = d.querySelector(".flip");
  if (b) b.textContent = FLIP[c.dir][1];
  if (!f) return;
  const p = d.querySelector(".cv"),
    z = d.querySelector(".cz");
  p.style.height = tall(c) + "px";
  z.style.width = f.w + "px";
  z.style.height = f.h + "px";
  z.style.transform = `translate(${home(f) + v.x}px, ${v.y}px) scale(${v.k})`;
  p.classList.toggle("away", away);
  bars(c);
  if (c.paint) c.paint();
  d.querySelector(".tip").textContent = away
    ? "drag or swipe to pan"
    : f.s * v.k < 0.995
      ? "shrunk · pinch to read"
      : "pinch to zoom";
}
/* A scroll bar shows on an edge of the window only while the chart runs
   past it that way: along the bottom when it is wider, down the right when
   it is taller. Its thumb's length is how much of the chart shows, and it
   sits where the window looks. */
function bars(c) {
  const f = c.fit,
    v = c.view,
    d = c.el;
  axis(d.querySelector(".sb.x"), f.vw, f.w * v.k, -(home(f) + v.x), true);
  axis(d.querySelector(".sb.y"), tall(c), f.h * v.k, -v.y, false);
}
function axis(bar, frame, content, at, wide) {
  const on = content > frame + 0.5;
  bar.classList.toggle("on", on);
  if (!on) return;
  const t = bar.firstChild,
    track = wide ? bar.clientWidth : bar.clientHeight;
  const len = Math.max(24, (track * frame) / content),
    spot = Math.min(1, Math.max(0, at / (content - frame)));
  t.style[wide ? "width" : "height"] = len + "px";
  t.style[wide ? "left" : "top"] = spot * (track - len) + "px";
}
/* Bigger than the window, no edge comes inside it. Smaller, half of it
   stays in view. x counts from the middle, where the chart sits at Fit. */
const keep = (pos, content, frame, from = 0) => {
  const [lo, hi] =
    content > frame
      ? [frame - content, 0]
      : [-content / 2, frame - content / 2];
  return Math.min(hi - from, Math.max(lo - from, pos));
};
/* The rows of the window I can see. The page may scroll its top above
   main, or its bottom below it. A chart pans between these, so its top
   and bottom always come into sight. */
function seen(c) {
  const k = scaleOf(c),
    r = c.el.querySelector(".cv").getBoundingClientRect(),
    main = c.el.closest("main");
  const m = main
    ? main.getBoundingClientRect()
    : { top: 0, bottom: innerHeight };
  const t = Math.max(0, (m.top - r.top) / k);
  const b = Math.min(tall(c), (m.bottom - r.top) / k);
  return b > t ? { t, b } : { t: 0, b: tall(c) };
}
/* Shrunk below Fit, a chart sits centred at the window's top, and never pans. */
const clampView = (c, v) => {
  if (!c.fit) return v;
  if (v.k < 1) return { k: v.k, x: (c.fit.w * (1 - v.k)) / 2, y: 0 };
  const s = seen(c);
  return {
    k: v.k,
    x: keep(v.x, c.fit.w * v.k, c.fit.vw, home(c.fit)),
    y: keep(v.y, c.fit.h * v.k, s.b - s.t, -s.t),
  };
};
function zoomTo(c, k, at) {
  const v = c.view,
    k1 = Math.abs(k - 1) < 1e-6 ? 1 : k,
    next = Math.min(MAX, Math.max(MIN, k1));
  if (!c.fit || next === v.k) return;
  if (next === 1) {
    c.view = { ...FIT };
    return repaint(c);
  }
  if (next < 1) {
    c.view = clampView(c, { k: next });
    return repaint(c);
  }
  const r = next / v.k,
    ax = at.x - home(c.fit);
  c.view = clampView(c, {
    k: next,
    x: ax - (ax - v.x) * r,
    y: at.y - (at.y - v.y) * r,
  });
  repaint(c);
}
/* + and − zoom around the middle of what shows. */
function centre(c) {
  const f = c.fit,
    v = c.view;
  if (!f) return { x: 0, y: 0 };
  const left = home(f) + v.x,
    x0 = Math.max(0, left),
    x1 = Math.min(f.vw, left + f.w * v.k);
  const s = seen(c),
    y0 = Math.max(s.t, v.y),
    y1 = Math.min(s.b, v.y + f.h * v.k);
  return {
    x: x1 > x0 ? (x0 + x1) / 2 : f.vw / 2,
    y: y1 > y0 ? (y0 + y1) / 2 : (s.t + s.b) / 2,
  };
}
async function flipIt(c) {
  const b = c.el.querySelector(".flip"),
    to = FLIP[c.dir][0];
  b.disabled = true;
  try {
    const svg = await svgOf(c.src, to);
    c.dir = DIR[c.src] = to;
    put(c, svg);
  } catch {}
  b.disabled = false;
}
/* The strip's zoom tools, and a pinch, are page.py's: ZOOM. A chart's own
   zoom, k, counts from its fitted size, so its size is the fit's times k.
   A swipe scrolls the page at Fit, and pans the chart away from it. A
   drag pans too. */
function wire(c) {
  const d = c.el,
    p = d.querySelector(".cv"),
    b = d.querySelector(".flip");
  /* Its window's width settles after the first fit, as a page measures its
     own: each new width fits the chart again, centred. Its height is the
     chart's own, so only a change of width counts. */
  new ResizeObserver(() => {
    if (!c.fit || c.fit.vw !== p.clientWidth) measure(c);
  }).observe(p);
  c.paint = zoomer(d.querySelector(".zt"), p, {
    scale: () => (c.fit ? c.fit.s * c.view.k : 0),
    bounds: () => [c.fit.s * MIN, c.fit.s * MAX],
    to: (s, at) =>
      zoomTo(
        c,
        s / c.fit.s,
        at ? { x: at.x / scaleOf(c), y: at.y / scaleOf(c) } : centre(c),
      ),
    fit: () => {
      c.view = { ...FIT };
      c.tall = 0;
      repaint(c);
    },
    fitted: () => atFit(c.view) && tall(c) === Math.max(c.fit.h, c.room || 0),
  });
  if (b) b.onclick = () => flipIt(c);
  scrub(c, d.querySelector(".sb.x"), true);
  scrub(c, d.querySelector(".sb.y"), false);
  /* The bottom edge, dragged, sets the window's height. The zoom grows or
     shrinks in step with it, around the window's middle, its top held
     still, down to a quarter of Fit. The edge
     stays under the pointer. Held past the bottom of main, the page
     scrolls on, and the window keeps growing. */
  const g = d.querySelector(".grip");
  const pull = () => {
    const q = c.pull,
      f = c.fit;
    if (!q || !f) return;
    const top = p.getBoundingClientRect().top;
    const h = Math.min(
      (q.h * MAX) / q.v.k,
      Math.max((q.h * MIN) / q.v.k, (q.at - q.off - top) / scaleOf(c)),
    );
    const k = (q.v.k * h) / q.h,
      r = k / q.v.k,
      ax = f.vw / 2 - home(f);
    c.tall = k > 1 ? h : 0;
    c.view = clampView(c, { k, x: ax - (ax - q.v.x) * r, y: q.v.y * r });
    repaint(c);
  };
  const roll = () => {
    const q = c.pull;
    if (!q) return;
    const main = d.closest("main");
    const floor = main ? main.getBoundingClientRect().bottom : innerHeight;
    if (main && q.at > floor && tall(c) < (q.h * MAX) / q.v.k - 0.5) {
      main.scrollTop += Math.min(20, 1 + (q.at - floor) / 3);
      pull();
    }
    requestAnimationFrame(roll);
  };
  g.addEventListener("pointerdown", (e) => {
    if (e.button !== 0 || !c.fit) return;
    e.preventDefault();
    c.pull = {
      id: e.pointerId,
      at: e.clientY,
      off: e.clientY - p.getBoundingClientRect().bottom,
      h: tall(c),
      v: { ...c.view },
    };
    g.setPointerCapture(e.pointerId);
    g.classList.add("drag");
    requestAnimationFrame(roll);
  });
  g.addEventListener("pointermove", (e) => {
    if (c.pull && c.pull.id === e.pointerId) {
      c.pull.at = e.clientY;
      pull();
    }
  });
  const release = (e) => {
    if (c.pull && c.pull.id === e.pointerId) {
      c.pull = null;
      g.classList.remove("drag");
    }
  };
  g.addEventListener("pointerup", release);
  g.addEventListener("pointercancel", release);
  p.addEventListener(
    "wheel",
    (e) => {
      if (!c.fit || e.ctrlKey) return;
      const unit =
        e.deltaMode === 1
          ? 16
          : e.deltaMode === 2
            ? p.clientHeight
            : 1 / scaleOf(c);
      const v = c.view;
      if (v.k <= 1) return;
      const next = clampView(c, {
        k: v.k,
        x: v.x - e.deltaX * unit,
        y: v.y - e.deltaY * unit,
      });
      if (next.x === v.x && next.y === v.y) return;
      e.preventDefault();
      c.view = next;
      repaint(c);
    },
    { passive: false },
  );
  p.addEventListener("pointerdown", (e) => {
    if (e.button !== 0 || c.view.k <= 1) return;
    c.drag = {
      id: e.pointerId,
      x: e.clientX,
      y: e.clientY,
      vx: c.view.x,
      vy: c.view.y,
      k: scaleOf(c),
    };
    p.setPointerCapture(e.pointerId);
    p.classList.add("drag");
  });
  p.addEventListener("pointermove", (e) => {
    const g = c.drag;
    if (!g || g.id !== e.pointerId) return;
    c.view = clampView(c, {
      k: c.view.k,
      x: g.vx + (e.clientX - g.x) / g.k,
      y: g.vy + (e.clientY - g.y) / g.k,
    });
    repaint(c);
  });
  const up = (e) => {
    if (c.drag && c.drag.id === e.pointerId) {
      c.drag = null;
      p.classList.remove("drag");
    }
  };
  p.addEventListener("pointerup", up);
  p.addEventListener("pointercancel", up);
}
/* A scroll bar's thumb drags the chart along its edge. A press on the bar
   beside the thumb brings the thumb there first. The bar never pans the
   window under it. */
function scrub(c, bar, wide) {
  const t = bar.firstChild,
    along = (e) => (wide ? e.clientX : e.clientY);
  bar.addEventListener("pointerdown", (e) => {
    if (e.button !== 0 || !c.fit) return;
    e.stopPropagation();
    e.preventDefault();
    const f = c.fit,
      v = c.view,
      r = bar.getBoundingClientRect(),
      k = scaleOf(c);
    const frame = wide ? f.vw : tall(c),
      content = (wide ? f.w : f.h) * v.k;
    const len = wide ? t.offsetWidth : t.offsetHeight,
      room = (wide ? r.width : r.height) / k - len;
    if (room <= 0) return;
    const per = (content - frame) / room,
      from = along(e);
    const at =
      e.target === t
        ? wide
          ? -(home(f) + v.x)
          : -v.y
        : ((from - (wide ? r.left : r.top)) / k - len / 2) * per;
    const go = (m) => {
      const to = at + ((along(m) - from) / k) * per;
      c.view = clampView(
        c,
        wide ? { ...c.view, x: -to - home(f) } : { ...c.view, y: -to },
      );
      repaint(c);
    };
    go(e);
    bar.setPointerCapture(e.pointerId);
    bar.classList.add("drag");
    bar.onpointermove = go;
    bar.onpointerup = bar.onpointercancel = () => {
      bar.onpointermove = null;
      bar.classList.remove("drag");
    };
  });
}
const fitAll = () =>
  document.querySelectorAll("#items .chart").forEach((d) => {
    measure(d.chart);
  });
addEventListener("resize", () => {
  charts();
  fitAll();
});
// The hub's zoom changes the page's width with no resize: every chart refits too.
addEventListener("ws-zoom", () => {
  charts();
  fitAll();
});
