/* studio.js — a prototype's tweaking tools, on the subject's page; picking and Send are prototype.js's. */
(() => {
  const $ = (id) => document.getElementById(id);
  const TOUCH = "(hover:none) and (pointer:coarse)";
  const touch = matchMedia(TOUCH).matches;
  if (!$("pbar") || !$("proto")) return;

  const WEIGHT_NAME = {
    300: "Light",
    400: "Regular",
    500: "Medium",
    600: "Semibold",
    700: "Bold",
    800: "Extra bold",
  };
  const EYE =
    '<svg viewBox="0 0 16 12" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.4">' +
    '<path d="M1 6s2.6-4.6 7-4.6S15 6 15 6s-2.6 4.6-7 4.6S1 6 1 6Z"/><circle cx="8" cy="6" r="2.1"/></svg>';
  const bars = (a) =>
    '<svg viewBox="0 0 14 12" aria-hidden="true" width="14" height="12" stroke="currentColor" stroke-width="1.6" ' +
    'stroke-linecap="round">' +
    [2, 6, 10]
      .map((y, i) => {
        const l = i === 1 ? 8 : 12,
          x = a === "left" ? 1 : a === "right" ? 13 - l : (14 - l) / 2;
        return `<path d="M${x} ${y}h${l}"/>`;
      })
      .join("") +
    "</svg>";

  /* What goes inside every frame: Point's outlines and name tag, the
     classes a hand edit reaches each of a part's words by, and the eye's
     light, a purple fade over what one value changes. */
  const FRAME_CSS = `
.pp-hover { outline:2px dashed #60a5fa !important; outline-offset:2px; cursor:crosshair !important; }
.pp-on { outline:2px solid #60a5fa !important; outline-offset:2px; }
.pp-c, .pp-c * { color:var(--pp-c) !important; }
.pp-f, .pp-f * { font-size:var(--pp-fs) !important; line-height:var(--pp-lh) !important; }
table.pp-p th, table.pp-p td { padding:var(--pp-pt) var(--pp-pr) var(--pp-pb) var(--pp-pl) !important; }
.pp-hide { display:none !important; }
#pp-eye { position:absolute; left:0; top:0; pointer-events:none; z-index:2147483646; }
#pp-eye i { position:absolute; background:rgba(168,85,247,.38); box-shadow:inset 0 0 0 1px rgba(168,85,247,.95);
  animation:pp-fade .9s ease-in-out infinite alternate; }
#pp-eye i.zero { background:none; box-shadow:0 0 0 2px #a855f7; }
#pp-eye i.near { background:none; box-shadow:inset 0 0 0 2px rgba(168,85,247,.7); animation:none; }
#pp-eye i.line { background:#a855f7; }
#pp-eye i.round { background:rgba(168,85,247,.25); box-shadow:inset 0 0 0 3px #a855f7; }
#pp-eye i.ring { background:none; box-shadow:inset 0 0 14px 4px rgba(168,85,247,.8); border-radius:10px; }
#pp-eye b { position:absolute; padding:2px 7px; border-radius:4px; background:#a855f7; color:#fff;
  font:700 11px/16px ui-monospace,Menlo,monospace; white-space:nowrap; }
@keyframes pp-fade { from { opacity:.35; } to { opacity:1; } }
#pp-tag { position:absolute; z-index:2147483647; pointer-events:none; padding:2px 6px; border-radius:4px;
  background:#60a5fa; color:#0f1115; font:700 11px/16px ui-monospace,Menlo,monospace; white-space:nowrap; }
html.pp-drawing, html.pp-drawing * { cursor:crosshair !important; touch-action:none !important; user-select:none !important; }
#pp-marks { position:absolute; left:0; top:0; pointer-events:none; z-index:2147483645; overflow:visible; }
`;
  // The frame's own layers, which no hand edit or mark ever counts as the screen's.
  const OWN = new Set(["pp-eye", "pp-tag", "pp-marks"]);

  let D = {};
  // My look's values, as #proto carries them.
  let COLOURS = [],
    SIZES = [],
    UNIT = 4,
    RADII = [],
    STEPS = [],
    WEIGHTS = [],
    COLUMNS = [];
  function read() {
    const got = protoRead.read({});
    if (!got) return;
    D = got;
    const v = D.VALUES || {};
    COLOURS = v.colours || [];
    SIZES = v.sizes || [];
    UNIT = v.unit || 4;
    RADII = v.radii || [];
    STEPS = v.steps || [];
    WEIGHTS = v.weights || [];
    COLUMNS = v.columns || [];
  }

  /* point: whether Point is on. parts: each pointed part, in the order
     pointed, as {key, code, where, was, edit, past}: was holds the values
     it began with, edit each hand edit, past the edits before the last, for
     Undo. cur is the part the edit panel shows, eye the row whose value is
     lit, preview an option under the pointer, shown on its part, unkept. */
  let point = false,
    parts = [],
    cur = "",
    eye = null,
    preview = null;
  /* mode: '' or the mark a drag draws, 'box' or 'arrow'. marks: each drawn,
     as {kind, doc, f, x1, y1, x2, y2, said}, in page pixels. drag: the mark
     being drawn. before: while held, the frames show no hand edit. */
  let mode = "",
    marks = [],
    drag = null,
    before = false;

  function h(tag, cls, attrs, ...kids) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v);
    for (const k of kids) if (k != null && k !== false) e.append(k);
    return e;
  }
  const count = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

  /* ---- a part: its name, its code, its values -------------------------------- */

  const sel = (key) => {
    const q = key.replace(/["\\]/g, "\\$&");
    return `[data-part="${q}"], [data-pp-part="${q}"]`;
  };
  const KINDS = {
    table: "table",
    button: "button",
    a: "link",
    input: "field",
    textarea: "field",
    select: "field",
    label: "field",
    h1: "title",
    h2: "title",
    h3: "title",
    h4: "title",
    h5: "title",
    h6: "title",
    tr: "row",
    td: "cell",
    th: "cell",
    li: "item",
    ul: "list",
    ol: "list",
    img: "image",
    svg: "icon",
    p: "line",
    form: "form",
    nav: "menu",
  };
  // A mark inside words is part of them: pointed at, its words are.
  const INLINE = new Set([
    "b",
    "i",
    "em",
    "strong",
    "code",
    "small",
    "u",
    "mark",
    "sub",
    "sup",
    "path",
    "circle",
    "rect",
    "line",
    "polyline",
    "polygon",
    "g",
    "use",
    "tspan",
  ]);

  function kindOf(el) {
    const named = KINDS[el.localName];
    if (named) return named;
    if (el.getAttribute("role") === "button") return "button";
    if (!el.children.length) return "text";
    const cs = el.ownerDocument.defaultView.getComputedStyle(el);
    if (
      parseFloat(cs.borderTopWidth) ||
      cs.boxShadow !== "none" ||
      !/^(rgba\(0, 0, 0, 0\)|transparent)$/.test(cs.backgroundColor)
    )
      return "card";
    if (cs.display.includes("flex") && !cs.flexDirection.startsWith("column"))
      return "row";
    return "group";
  }
  // The nearest heading inside a part, else its first line of words, as
  // drawn: a few of them. innerText keeps the breaks textContent runs together.
  function wordsOf(el) {
    const head = el.matches("h1, h2, h3, h4, h5, h6")
      ? el
      : el.querySelector("h1, h2, h3, h4, h5, h6");
    const first =
      ((head || el).innerText || (head || el).textContent || "")
        .split("\n")
        .map((s) => s.trim())
        .find(Boolean) || "";
    return first
      .replace(/\s+/g, " ")
      .split(" ")
      .slice(0, 3)
      .join(" ")
      .slice(0, 28);
  }
  function nameOf(el) {
    if (el.dataset.part) return el.dataset.part;
    if (el.dataset.ppPart) return el.dataset.ppPart;
    return ["the", wordsOf(el), kindOf(el)].filter(Boolean).join(" ");
  }
  // A part's code: its first class, as .pt-example, else its tag. A class Point added is never it.
  const codeOf = (el) => {
    const c = [...el.classList].find((x) => !x.startsWith("pp-"));
    return c ? `.${c}` : el.localName;
  };
  /* The part a click or a pointer means: a part a variation marks with
     data-part, else the element under it, a mark inside words giving way to
     the words around it. */
  function pointed(t) {
    const body = t.ownerDocument.body,
      marked = t.closest("[data-part]");
    if (marked && marked !== body) return marked;
    let el = t;
    while (el !== body && INLINE.has(el.localName) && el.parentElement)
      el = el.parentElement;
    return el === body || el === t.ownerDocument.documentElement ? null : el;
  }
  /* A part in a frame: the elements named so; else the first one its code
     names by that name, which is then marked, so its name stays when its
     words change. */
  function find(d, p) {
    const marked = [...d.querySelectorAll(sel(p.key))];
    if (marked.length) return marked;
    let found = [];
    try {
      found = d.querySelectorAll(
        p.code.startsWith(".")
          ? `.${d.defaultView.CSS.escape(p.code.slice(1))}`
          : p.code,
      );
    } catch (_e) {}
    for (const el of found) {
      if (nameOf(el) !== p.key) continue;
      el.dataset.ppPart = p.key;
      return [el];
    }
    return [];
  }

  /* How a part's own parts sit: what Gap can space. */
  function flowOf(doc, el) {
    if (el.tagName === "TABLE") return "table";
    if (el.children.length < 2) return "none";
    const cs = doc.defaultView.getComputedStyle(el);
    if (cs.display.includes("flex") && !cs.flexDirection.startsWith("column"))
      return cs.justifyContent === "space-between" ? "spread" : "row";
    return "column";
  }
  // The colour token a computed colour matches, or the colour itself, typed.
  function nameColour(doc, value) {
    if (!value || value === "rgba(0, 0, 0, 0)") return "none";
    const probe = doc.createElement("i");
    doc.body.append(probe);
    let found = "";
    for (const [n] of COLOURS) {
      probe.style.color = `var(--${n})`;
      if (doc.defaultView.getComputedStyle(probe).color === value) {
        found = n;
        break;
      }
    }
    probe.remove();
    if (found) return found;
    const m = value.match(/\d+/g);
    return m
      ? `typed #${m
          .slice(0, 3)
          .map((x) => (+x).toString(16).padStart(2, "0"))
          .join("")}`
      : value;
  }
  // A side's value, in whole pixels.
  const px_ = (v) => Math.round(parseFloat(v) || 0);
  // Padding's and margin's sides, as a part's values name them: top, right, bottom, left.
  const PAD = ["pt", "pr", "pb", "pl"],
    MAR = ["mt", "mr", "mb", "ml"];
  const SIDE = {
    pt: "paddingTop",
    pr: "paddingRight",
    pb: "paddingBottom",
    pl: "paddingLeft",
    mt: "marginTop",
    mr: "marginRight",
    mb: "marginBottom",
    ml: "marginLeft",
  };
  const SIDE_WORD = {
    pt: "top",
    pr: "right",
    pb: "bottom",
    pl: "left",
    mt: "top",
    mr: "right",
    mb: "bottom",
    ml: "left",
  };
  // Which sides wear a border, as Border sides names them: all, one, none, or several.
  function sidesOf(cs) {
    const on = ["top", "right", "bottom", "left"].filter(
      (s) => parseFloat(cs[`border${upper(s)}Width`]) > 0,
    );
    return on.length === 4
      ? "all"
      : on.length === 0
        ? "none"
        : on.length === 1
          ? on[0]
          : on.join(", ");
  }
  const ALIGN_OF = {
    "flex-start": "start",
    start: "start",
    center: "centre",
    "flex-end": "end",
    end: "end",
    stretch: "stretch",
    normal: "stretch",
  };
  const JUSTIFY_OF = {
    "flex-start": "start",
    start: "start",
    normal: "start",
    center: "centre",
    "flex-end": "end",
    end: "end",
    "space-between": "space between",
  };
  /* How wide a part is against its row: the row's width it fills, or its
     content's width it hugs, read by drawing it once at its content's
     width and putting it back. */
  function widthOf(doc, el) {
    const up = el.parentElement,
      win = doc.defaultView;
    const ucs = win.getComputedStyle(up),
      room = up.clientWidth - px_(ucs.paddingLeft) - px_(ucs.paddingRight);
    const was = Math.round(el.getBoundingClientRect().width),
      style = el.getAttribute("style");
    Object.assign(el.style, {
      width: "fit-content",
      flexGrow: "0",
      alignSelf: "flex-start",
    });
    const content = Math.round(el.getBoundingClientRect().width);
    if (style === null) el.removeAttribute("style");
    else el.setAttribute("style", style);
    return {
      measured: was,
      fills: was >= room - 1,
      hugs: Math.abs(was - content) <= 1,
    };
  }
  /* A part's values as it stands, the ones its edit panel offers. */
  function measure(doc, el) {
    const win = doc.defaultView,
      cs = win.getComputedStyle(el),
      table = el.tagName === "TABLE";
    // A table's padding is its cells'.
    const pcs = table
      ? win.getComputedStyle(el.querySelector("td, th") || el)
      : cs;
    const leaf = [...el.querySelectorAll("*")].every((c) =>
      ["B", "I", "EM", "STRONG", "SPAN", "A", "CODE"].includes(c.tagName),
    );
    const flex = cs.display.includes("flex");
    const max =
      cs.maxWidth === "none"
        ? "none"
        : (COLUMNS.find(([, v]) => {
            const probe = doc.createElement("i");
            probe.style.width = v;
            doc.body.append(probe);
            const at = probe.getBoundingClientRect().width;
            probe.remove();
            return Math.abs(at - parseFloat(cs.maxWidth)) < 1;
          }) || [`typed ${cs.maxWidth}`])[0];
    return {
      pt: px_(pcs.paddingTop),
      pr: px_(pcs.paddingRight),
      pb: px_(pcs.paddingBottom),
      pl: px_(pcs.paddingLeft),
      mt: px_(cs.marginTop),
      mr: px_(cs.marginRight),
      mb: px_(cs.marginBottom),
      ml: px_(cs.marginLeft),
      ...widthOf(doc, el),
      // It holds parts: Direction, Align and Justify apply. Words, a title, a table or a field hold none.
      holds:
        !leaf &&
        !table &&
        el.children.length > 0 &&
        !/^(H[1-6]|P|INPUT|TEXTAREA|SELECT|IMG|SVG|BUTTON)$/i.test(el.tagName),
      kids: el.children.length,
      dir: flex && !cs.flexDirection.startsWith("column") ? "row" : "column",
      items: flex ? ALIGN_OF[cs.alignItems] || "stretch" : "stretch",
      justify: flex ? JUSTIFY_OF[cs.justifyContent] || "start" : "start",
      sides: sidesOf(cs),
      max,
      hide: "shown",
      // A collapsed table's rows touch: its spacing is drawn as none.
      between: Math.round(
        parseFloat(
          table
            ? cs.borderCollapse === "collapse"
              ? "0"
              : cs.borderSpacing.split(" ").pop()
            : cs.rowGap,
        ) || 0,
      ),
      words: nameColour(doc, cs.color),
      fill: nameColour(doc, cs.backgroundColor),
      edge: parseFloat(cs.borderTopWidth)
        ? nameColour(doc, cs.borderTopColor)
        : "none",
      size: (SIZES.find(([, v]) =>
        v.startsWith(`${cs.fontSize} / ${cs.lineHeight}`),
      ) || [`typed ${cs.fontSize}`])[0],
      text: el.textContent || "",
      radius: (RADII.find(([, v]) => v === cs.borderTopLeftRadius) || [
        `typed ${cs.borderTopLeftRadius}`,
      ])[0],
      shadow: cs.boxShadow === "none" ? "none" : "elevation",
      weight: cs.fontWeight,
      align:
        cs.textAlign === "center"
          ? "centre"
          : cs.textAlign === "right" || cs.textAlign === "end"
            ? "right"
            : "left",
      // Words alone: no child but inline marks, so a table or a card never counts.
      leaf,
      flow: flowOf(doc, el),
    };
  }

  /* ---- hand edits ---------------------------------------------------------------- */

  /* Each hand edit, drawn on one frame. The style a part came with is kept,
     so a hand edit taken back leaves it as built. Order moves a part among
     its neighbours, one step each. */
  function paint(d, list) {
    for (const p of list) {
      for (const el of find(d, p)) {
        if (el.dataset.ppBase === undefined)
          el.dataset.ppBase = el.getAttribute("style") || "";
        if (el.dataset.ppHtml === undefined && p.was.leaf)
          el.dataset.ppHtml = el.innerHTML;
        el.setAttribute("style", el.dataset.ppBase);
        el.classList.remove("pp-c", "pp-f", "pp-p", "pp-hide");
        const e = p.edit,
          w = p.was,
          s = el.style;
        // Each side on its own: Vertical sets top and bottom, Horizontal left and right.
        const padded = PAD.some((k) => e[k] != null);
        if (padded && el.tagName === "TABLE") {
          el.classList.add("pp-p");
          for (const k of PAD)
            s.setProperty(`--pp-${k}`, `${e[k] != null ? e[k] : w[k]}px`);
        } else for (const k of PAD) if (e[k] != null) s[SIDE[k]] = `${e[k]}px`;
        for (const k of MAR) if (e[k] != null) s[SIDE[k]] = `${e[k]}px`;
        // A part stacked as a block lays its parts out only as a column of flex.
        const flowing = () => {
          if (d.defaultView.getComputedStyle(el).display === "block") {
            s.display = "flex";
            s.flexDirection = "column";
          }
        };
        if (e.between != null && el.tagName === "TABLE") {
          s.borderCollapse = "separate";
          s.borderSpacing = `0 ${e.between}px`;
        } else if (e.between != null) {
          s.gap = `${e.between}px`;
          flowing();
        }
        if (e.dir) {
          flowing();
          s.flexDirection = e.dir;
        }
        if (e.items) {
          flowing();
          s.alignItems = {
            start: "flex-start",
            centre: "center",
            end: "flex-end",
            stretch: "stretch",
          }[e.items];
        }
        if (e.justify) {
          flowing();
          s.justifyContent = {
            start: "flex-start",
            centre: "center",
            end: "flex-end",
            "space between": "space-between",
          }[e.justify];
        }
        if (e.words) {
          el.classList.add("pp-c");
          s.setProperty("--pp-c", `var(--${e.words})`);
        }
        if (e.fill)
          s.background = e.fill === "none" ? "none" : `var(--${e.fill})`;
        if (e.edge)
          s.border = e.edge === "none" ? "0" : `1px solid var(--${e.edge})`;
        if (e.sides) {
          // The border's colour: the one picked, else its own, else my look's border.
          const colour =
            e.edge && e.edge !== "none"
              ? e.edge
              : w.edge !== "none"
                ? w.edge
                : "border";
          for (const side of ["top", "right", "bottom", "left"]) {
            s[`border${upper(side)}`] =
              e.sides === "all" || e.sides === side
                ? `1px solid var(--${colour})`
                : "0";
          }
        }
        if (e.max) s.maxWidth = e.max === "none" ? "none" : `var(--${e.max})`;
        if (e.hide === "hidden") el.classList.add("pp-hide");
        if (e.size) {
          const [fs, lh] = (
            (SIZES.find(([n]) => n === e.size) || [])[1] || "15px / 24px"
          ).split(" / ");
          el.classList.add("pp-f");
          s.setProperty("--pp-fs", fs);
          s.setProperty("--pp-lh", lh);
        }
        if (e.radius)
          s.borderRadius = e.radius === "none" ? "0" : `var(--${e.radius})`;
        if (e.shadow)
          s.boxShadow = e.shadow === "none" ? "none" : "var(--elevation)";
        if (e.weight) s.fontWeight = e.weight;
        if (e.align) s.textAlign = e.align === "centre" ? "center" : e.align;
        if (e.width === "fill") {
          s.width = "100%";
          s.alignSelf = "stretch";
          s.maxWidth = "none";
        }
        if (e.width === "hug") {
          s.width = "fit-content";
          s.flexGrow = "0";
          s.alignSelf = "flex-start";
        }
        // Its words change only by a hand edit; taken back, they return as built.
        if (
          p.was.leaf &&
          el.dataset.ppHtml !== undefined &&
          el.getAttribute("contenteditable") !== "true"
        ) {
          if (e.text != null) {
            if (el.textContent !== e.text) el.textContent = e.text;
          } else if (el.innerHTML !== el.dataset.ppHtml)
            el.innerHTML = el.dataset.ppHtml;
        }
        const want = e.order || 0,
          have = +(el.dataset.ppOrder || 0);
        for (let i = 0; i < Math.abs(want - have); i++) {
          if (want < have && el.previousElementSibling)
            el.parentElement.insertBefore(el, el.previousElementSibling);
          if (want > have && el.nextElementSibling)
            el.parentElement.insertBefore(el.nextElementSibling, el);
        }
        el.dataset.ppOrder = want;
      }
    }
  }

  /* A hand edit taken back to its part's own value is no hand edit. */
  function live_(p) {
    const e = p.edit,
      w = p.was,
      out = {};
    for (const k of [
      ...PAD,
      ...MAR,
      "between",
      "words",
      "fill",
      "edge",
      "size",
      "text",
      "radius",
      "shadow",
      "weight",
      "align",
      "dir",
      "items",
      "justify",
      "sides",
      "max",
      "hide",
    ]) {
      if (e[k] != null && e[k] !== w[k]) out[k] = e[k];
    }
    if (e.width) out.width = e.width;
    if (e.order) out.order = e.order;
    return out;
  }
  /* One box's sides as the line names them: "vertical 8 to 12" when top
     and bottom began and end alike, else each side alone. */
  function sidesSaid(word, [t, r, b, l], e, w) {
    const out = [];
    for (const [name, a, z] of [
      ["vertical", t, b],
      ["horizontal", l, r],
    ]) {
      const moved = e[a] != null || e[z] != null,
        ea = e[a] ?? w[a],
        ez = e[z] ?? w[z];
      if (!moved) continue;
      if (w[a] === w[z] && ea === ez)
        out.push(`${word} ${name} ${w[a]} to ${ea}`);
      else
        for (const k of [a, z])
          if (e[k] != null)
            out.push(`${word} ${SIDE_WORD[k]} ${w[k]} to ${e[k]}`);
    }
    return out;
  }
  function said(p) {
    const e = live_(p),
      w = p.was,
      out = [];
    out.push(
      ...sidesSaid("padding", PAD, e, w),
      ...sidesSaid("margin", MAR, e, w),
    );
    if (e.between != null) out.push(`gap ${w.between} to ${e.between}`);
    if (e.dir) out.push(`direction ${e.dir}`);
    if (e.items) out.push(`align ${e.items}`);
    if (e.justify) out.push(`justify ${e.justify}`);
    if (e.sides) out.push(`border sides ${e.sides}`);
    if (e.max) out.push(`max width ${e.max}`);
    if (e.hide) out.push(e.hide);
    if (e.words) out.push(`text colour ${e.words}`);
    if (e.fill) out.push(`background ${e.fill}`);
    if (e.edge) out.push(`border ${e.edge}`);
    if (e.size) out.push(`font size ${w.size} to ${e.size}`);
    if (e.weight) out.push(`font weight ${w.weight} to ${e.weight}`);
    if (e.align) out.push(`text align ${e.align}`);
    if (e.text != null) out.push(`text "${e.text}"`);
    if (e.radius) out.push(`corner radius ${w.radius} to ${e.radius}`);
    if (e.shadow) out.push(`shadow ${e.shadow}`);
    if (e.width) out.push(`width ${e.width}`);
    if (e.order)
      out.push(`move ${e.order < 0 ? "up" : "down"} ${Math.abs(e.order)}`);
    return out.join("; ");
  }
  const changes = (p) => Object.keys(live_(p)).length;
  const edits = () => parts.reduce((n, p) => n + changes(p), 0);

  /* ---- the frames ------------------------------------------------------------------ */

  const frames = () => [...document.querySelectorAll("#stage iframe")];
  // A frame still blank, its screen not yet loaded, holds no part.
  const docs = () =>
    frames()
      .flatMap(reach)
      .filter((d) => d?.getElementById("pp-tag"));
  /* A stage frame's document, and the same-origin documents framed inside it:
     a screen may frame an email of its own, and events never cross to the outer one. */
  function reach(f) {
    const within = (d) => [
      d,
      ...[...d.querySelectorAll("iframe")].flatMap((i) => {
        try {
          return i.contentDocument ? within(i.contentDocument) : [];
        } catch (_e) {
          return [];
        }
      }),
    ];
    try {
      return f.contentDocument ? within(f.contentDocument) : [];
    } catch (_e) {
      return [];
    }
  }
  /* The option a frame shows, as prototype.js names it on the frame: its
     variation k, as 2/v1, its look n or "", and its size. */
  function optOf(f) {
    const at = f.closest(".pp-frame")?.dataset || {};
    return {
      k: at.k || "",
      n: at.n || "",
      size: f.closest(".pp-fw")?.dataset.size || "",
    };
  }
  // A frame's document's own frame.
  const frameOf = (d) => frames().find((f) => reach(f).includes(d));
  // Whether part or mark x belongs on the option frame f shows.
  const on = (x, f) => {
    const o = optOf(f);
    return x.k === o.k && x.n === o.n;
  };
  // An option as the line names it: g2/v1, or g2/v1 look 2.
  const optName = (x) => `g${x.k}${x.n ? ` look ${x.n}` : ""}`;
  const upper = (s) => s.charAt(0).toUpperCase() + s.slice(1);
  // prototype.js keeps the address a frame stands at in its data-at.
  const standsAt = (f, keys) => {
    const q = new URL(f.dataset.at || f.src, location.href).searchParams;
    return keys
      .map((key) => q.get(key))
      .filter(Boolean)
      .join(", ");
  };
  // The situation a frame shows, Light or Dark aside: what a mark is tied to.
  const sitOf = (f) => standsAt(f, ["who", "step", "data"]);
  // As the line names it: Company, Text code, Wrong code, Light.
  const whereOf = (f) =>
    [sitOf(f), upper(standsAt(f, ["look"]))].filter(Boolean).join(", ");
  /* Where a part was pointed: the one situation the frames show, else the
     one it was pointed in. */
  function placed(p) {
    const all_ = new Set(frames().map(whereOf));
    return all_.size === 1 ? [...all_][0] : p.where;
  }
  const hooked = new WeakSet();

  function quiet(d) {
    d.querySelectorAll(".pp-hover").forEach((x) => {
      x.classList.remove("pp-hover");
    });
    d.getElementById("pp-tag").hidden = true;
  }
  /* A frame's document, taken in once it has loaded: its style, its tag, and
     Point's pointer and click. Whatever the screen draws late, or draws
     again, wears each hand edit anew. */
  function hook(f, framed = f) {
    let d;
    try {
      d = framed.contentDocument;
    } catch (_e) {
      return;
    }
    if (!d?.body || d.URL === "about:blank" || hooked.has(d)) return;
    hooked.add(d);
    // A frame inside this document is its own document: hooked too, as part of the same stage frame.
    d.addEventListener(
      "load",
      (e) => {
        if (e.target.tagName === "IFRAME") hook(f, e.target);
      },
      true,
    );
    d.querySelectorAll("iframe").forEach((i) => {
      hook(f, i);
    });
    const style = d.createElement("style");
    style.textContent = FRAME_CSS;
    d.head.append(style);
    const tag = d.createElement("div");
    tag.id = "pp-tag";
    tag.hidden = true;
    d.body.append(tag);
    d.addEventListener("mouseover", (e) => {
      if (!point) return;
      d.querySelectorAll(".pp-hover").forEach((x) => {
        x.classList.remove("pp-hover");
      });
      const el = pointed(e.target);
      if (!el) {
        tag.hidden = true;
        return;
      }
      el.classList.add("pp-hover");
      const r = el.getBoundingClientRect(),
        win = d.defaultView;
      tag.textContent = nameOf(el);
      tag.hidden = false;
      tag.style.left = `${r.left + win.scrollX}px`;
      tag.style.top = `${Math.max(0, r.top + win.scrollY - 20)}px`;
    });
    d.documentElement.addEventListener("mouseleave", () => quiet(d));
    d.addEventListener(
      "click",
      (e) => {
        // While a mark is drawn, a click reaches nothing on the screen.
        if (mode) {
          e.preventDefault();
          e.stopPropagation();
          return;
        }
        if (!point || e.target.closest("[contenteditable]")) return;
        e.preventDefault();
        e.stopPropagation();
        const el = pointed(e.target);
        if (el) pin(f, d, el);
      },
      true,
    );
    // A drag draws the mark Box or Arrow names, in page pixels.
    const at = (e) => [
      e.clientX + d.defaultView.scrollX,
      e.clientY + d.defaultView.scrollY,
    ];
    d.addEventListener(
      "pointerdown",
      (e) => {
        if (!mode || e.button > 0) return;
        e.preventDefault();
        const [x, y] = at(e);
        drag = { kind: mode, doc: d, f, x1: x, y1: y, x2: x, y2: y };
      },
      true,
    );
    d.addEventListener(
      "pointermove",
      (e) => {
        if (!drag || drag.doc !== d) return;
        e.preventDefault();
        [drag.x2, drag.y2] = at(e);
        sketch(d);
      },
      true,
    );
    d.addEventListener(
      "pointerup",
      (e) => {
        if (!drag || drag.doc !== d) return;
        [drag.x2, drag.y2] = at(e);
        keep(drag);
      },
      true,
    );
    d.addEventListener(
      "pointercancel",
      () => {
        drag = null;
        sketch(d);
      },
      true,
    );
    /* What the screen draws late, or again, takes each hand edit; its own
       layer is no change. Only this frame is drawn again. */
    let timer = 0;
    new d.defaultView.MutationObserver((list) => {
      if (
        list.every((m) =>
          [...m.addedNodes, ...m.removedNodes].every((n) => OWN.has(n.id)),
        )
      )
        return;
      clearTimeout(timer);
      timer = setTimeout(() => refresh(d), 80);
    }).observe(d.body, { childList: true, subtree: true });
    refresh();
  }
  /* On my phone, the pointed part rises to the top of the page, clear of the panel. */
  function rise(f, el) {
    const main = $("main");
    if (!touch) return;
    const scale = f.getBoundingClientRect().width / f.offsetWidth || 1;
    const top =
      f.getBoundingClientRect().top +
      el.getBoundingClientRect().top * scale -
      main.getBoundingClientRect().top;
    main.scrollBy({ top: top - 12, behavior: "smooth" });
  }

  /* Pinning: a part clicked, or reached by Bigger and Smaller, joins the
     pointed parts and opens in the edit panel: on a Mac, the page's panel,
     on its Edit tab, prototype.js's. */
  function pin(f, d, el) {
    const key = nameOf(el),
      o = optOf(f);
    if (!touch) dispatchEvent(new CustomEvent("proto-tab", { detail: "edit" }));
    // A part belongs to its own variation and look: one name may sit in several.
    if (!parts.some((p) => p.key === key && p.k === o.k && p.n === o.n)) {
      el.dataset.ppPart = key;
      parts.push({
        key,
        k: o.k,
        n: o.n,
        code: codeOf(el),
        where: whereOf(f),
        was: measure(d, el),
        edit: {},
        past: [],
      });
    }
    setCur(key);
    requestAnimationFrame(() => rise(f, el));
  }
  // A pointed part's first element on screen, on its own option, with its frame and document.
  function pinned(p) {
    for (const f of frames().filter((x) => on(p, x)))
      for (const d of reach(f)) {
        const el = d.getElementById("pp-tag") && find(d, p)[0];
        if (el) return { f, d, el };
      }
    return null;
  }
  // The part holding a part, never the page itself; and the first part drawn inside it.
  const outer = (el) =>
    el.parentElement && el.parentElement !== el.ownerDocument.body
      ? el.parentElement
      : null;
  const inner = (el) =>
    [...el.children].find(
      (c) =>
        !OWN.has(c.id) &&
        !["style", "script"].includes(c.localName) &&
        c.getBoundingClientRect().width > 0,
    ) || null;
  /* Bigger pins the part holding the pinned one, Smaller the first inside
     it. The part left behind leaves the list, unless it holds a hand edit. */
  function climb(key, up) {
    const p = parts.find((x) => x.key === key),
      at = p && pinned(p);
    const next = at && (up ? outer(at.el) : inner(at.el));
    if (!next) return;
    if (!changes(p)) {
      parts = parts.filter((x) => x !== p);
      delete at.el.dataset.ppPart;
    }
    pin(at.f, at.d, next);
  }

  /* ---- marks: a box or an arrow drawn on a frame ---------------------------------------- */

  const SVG = "http://www.w3.org/2000/svg";
  const AMBER = "#f59e0b";
  /* Each mark drawn, with the number the line names, on every frame of
     its own option and situation, Light or Dark, at any size: it survives
     any change of view. On another size or zoom it stands as far across,
     in proportion; its line keeps the view it was drawn in. */
  function sketch(d) {
    const old = d.getElementById("pp-marks");
    if (old) old.remove();
    const f = frameOf(d);
    if (!f) return;
    const o = optOf(f),
      sit = sitOf(f),
      wide = protoRead.wideOf(o.size);
    const mine = marks
      .map((m, i) => [m, i + 1])
      .filter(([m]) => on(m, f) && m.sit === sit)
      .map(([m, n]) => {
        const r = wide / (m.wide || protoRead.sizeOf(m.size).w);
        return r === 1 ? [m, n] : [{ ...m, x1: m.x1 * r, x2: m.x2 * r }, n];
      });
    if (drag && drag.doc === d) mine.push([drag, marks.length + 1]);
    if (!mine.length) return;
    const root = d.documentElement,
      svg = d.createElementNS(SVG, "svg");
    svg.id = "pp-marks";
    svg.setAttribute("width", root.scrollWidth);
    svg.setAttribute("height", root.scrollHeight);
    svg.innerHTML =
      `<defs><marker id="pp-head" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto">` +
      `<path d="M0 0L10 5L0 10z" fill="${AMBER}"/></marker></defs>` +
      mine
        .map(([m, n]) => {
          const x = Math.min(m.x1, m.x2),
            y = Math.min(m.y1, m.y2),
            w = Math.abs(m.x2 - m.x1),
            hh = Math.abs(m.y2 - m.y1);
          const shape =
            m.kind === "box"
              ? `<rect x="${x}" y="${y}" width="${w}" height="${hh}" rx="4" fill="rgba(245,158,11,.12)" stroke="${AMBER}" stroke-width="3"/>`
              : `<line x1="${m.x1}" y1="${m.y1}" x2="${m.x2}" y2="${m.y2}" stroke="${AMBER}" stroke-width="4" marker-end="url(#pp-head)"/>`;
          return (
            shape +
            `<circle cx="${m.x1}" cy="${m.y1}" r="10" fill="${AMBER}"/>` +
            `<text x="${m.x1}" y="${m.y1 + 4}" text-anchor="middle" font-family="system-ui, sans-serif" font-weight="700" font-size="12" fill="#0f1115">${n}</text>`
          );
        })
        .join("");
    d.body.append(svg);
  }
  // The parts wholly inside a box, outermost first, in client pixels.
  function inside(d, m) {
    const win = d.defaultView,
      L = Math.min(m.x1, m.x2) - win.scrollX,
      R = Math.max(m.x1, m.x2) - win.scrollX;
    const T = Math.min(m.y1, m.y2) - win.scrollY,
      B = Math.max(m.y1, m.y2) - win.scrollY,
      out = [];
    (function walk(el) {
      for (const c of el.children) {
        if (OWN.has(c.id)) continue;
        const r = c.getBoundingClientRect();
        if (!r.width || !r.height) continue;
        if (
          r.left >= L - 2 &&
          r.right <= R + 2 &&
          r.top >= T - 2 &&
          r.bottom <= B + 2
        )
          out.push(c);
        else if (r.right > L && r.left < R && r.bottom > T && r.top < B)
          walk(c);
      }
    })(d.body);
    return out;
  }
  // The part under a point of a frame, in page pixels.
  function under(d, x, y) {
    const t = d.elementFromPoint(
      x - d.defaultView.scrollX,
      y - d.defaultView.scrollY,
    );
    const el = t && pointed(t);
    return el ? nameOf(el) : "empty space";
  }
  /* A drag ends: a mark too small to mean anything is dropped; any other
     is kept, with what it says read once, as the screen stands. */
  function keep(m) {
    drag = null;
    if (Math.abs(m.x2 - m.x1) < 8 && Math.abs(m.y2 - m.y1) < 8) {
      sketch(m.doc);
      return;
    }
    // The mark keeps its own option, size and situation, and names them.
    Object.assign(m, optOf(m.f), { where: whereOf(m.f), sit: sitOf(m.f) });
    m.wide = protoRead.wideOf(m.size);
    const screen = protoRead.sizeOf(m.size).name,
      head = `${optName(m)} · ${screen}${m.where ? ` · ${m.where}` : ""}`;
    if (m.kind === "box") {
      const held = inside(m.doc, m).map(nameOf),
        x = Math.round(Math.min(m.x1, m.x2)),
        y = Math.round(Math.min(m.y1, m.y2));
      const what = held.length
        ? held.slice(0, 4).join(", ") +
          (held.length > 4 ? ` and ${held.length - 4} more` : "")
        : "empty space";
      m.head = head;
      m.said = `around ${what}; ${Math.round(Math.abs(m.x2 - m.x1))} by ${Math.round(Math.abs(m.y2 - m.y1))} px at ${x}, ${y}`;
    } else {
      m.head = head;
      m.said = `from ${under(m.doc, m.x1, m.y1)} to ${under(m.doc, m.x2, m.y2)}`;
    }
    marks.push(m);
    render();
  }
  const markSaid = (m, i) => `[${m.kind} ${i + 1} · ${m.head}] ${m.said}`;
  function dropMark(i) {
    marks.splice(i, 1);
    render();
  }
  function setMode(k) {
    mode = mode === k ? "" : k;
    if (mode) {
      point = false;
      cur = "";
      eye = null;
      docs().forEach(quiet);
    }
    render();
  }
  // While held, the frames show the variation as built: no hand edit.
  function setBefore(on) {
    if (before === on) return;
    before = on;
    for (const b of document.querySelectorAll(".pp-before"))
      b.classList.toggle("on", on);
    refresh();
  }

  /* The eye: what one value changes, lit in purple on a frame, its value on a tag. */
  function glow(d, p, e) {
    const old = d.getElementById("pp-eye");
    if (old) old.remove();
    if (!e || !p) return;
    const win = d.defaultView,
      sx = win.scrollX,
      sy = win.scrollY;
    const layer = d.createElement("div");
    layer.id = "pp-eye";
    d.body.append(layer);
    const lit = (x, y, w, hh, cls = "") => {
      if (w < 0.5 || hh < 0.5) return;
      const b = d.createElement("i");
      if (cls) b.className = cls;
      Object.assign(b.style, {
        left: `${x + sx}px`,
        top: `${y + sy}px`,
        width: `${w}px`,
        height: `${hh}px`,
      });
      layer.append(b);
    };
    const px = (v) => parseFloat(v) || 0;
    find(d, p).forEach((el, i) => {
      const r = el.getBoundingClientRect(),
        cs = win.getComputedStyle(el);
      const [bt, br, bb, bl] = [
        cs.borderTopWidth,
        cs.borderRightWidth,
        cs.borderBottomWidth,
        cs.borderLeftWidth,
      ].map(px);
      const [pt, pr, pb, pl] = [
        cs.paddingTop,
        cs.paddingRight,
        cs.paddingBottom,
        cs.paddingLeft,
      ].map(px);
      const [mt, mr, mb, ml] = [
        cs.marginTop,
        cs.marginRight,
        cs.marginBottom,
        cs.marginLeft,
      ].map(px);
      const kids = [...(el.tagName === "TABLE" ? el.rows : el.children)].map(
        (c) => c.getBoundingClientRect(),
      );
      const ink = () => {
        const range = d.createRange();
        range.selectNodeContents(el);
        for (const q of range.getClientRects())
          lit(q.left, q.top, q.width, q.height);
      };
      switch (e.kind) {
        case "inside":
          if (el.tagName === "TABLE") {
            for (const c of el.querySelectorAll("th, td")) {
              const q = c.getBoundingClientRect(),
                qs = win.getComputedStyle(c);
              lit(q.left, q.top, q.width, px(qs.paddingTop));
              lit(
                q.left,
                q.bottom - px(qs.paddingBottom),
                q.width,
                px(qs.paddingBottom),
              );
            }
            break;
          }
          lit(r.left + bl, r.top + bt, r.width - bl - br, pt);
          lit(r.left + bl, r.bottom - bb - pb, r.width - bl - br, pb);
          lit(r.left + bl, r.top + bt + pt, pl, r.height - bt - bb - pt - pb);
          lit(
            r.right - br - pr,
            r.top + bt + pt,
            pr,
            r.height - bt - bb - pt - pb,
          );
          break;
        case "outside":
          lit(r.left, r.top - mt, r.width, mt);
          lit(r.left, r.bottom, r.width, mb);
          lit(r.left - ml, r.top, ml, r.height);
          lit(r.right, r.top, mr, r.height);
          if (!mt && !mb && !ml && !mr)
            lit(r.left - 1, r.top - 1, r.width + 2, r.height + 2, "zero");
          break;
        case "between":
          for (let k = 1; k < kids.length; k++) {
            const a = kids[k - 1],
              b = kids[k];
            if (b.top >= a.bottom - 1)
              lit(
                r.left + bl + pl,
                a.bottom,
                r.width - bl - br - pl - pr,
                b.top - a.bottom,
              );
            else
              lit(
                a.right,
                r.top + bt + pt,
                b.left - a.right,
                r.height - bt - bb - pt - pb,
              );
          }
          break;
        case "fill":
          lit(r.left + bl, r.top + bt, r.width - bl - br, r.height - bt - bb);
          break;
        case "edge":
          lit(r.left, r.top, r.width, Math.max(bt, 2));
          lit(r.left, r.bottom - Math.max(bb, 2), r.width, Math.max(bb, 2));
          lit(r.left, r.top, Math.max(bl, 2), r.height);
          lit(r.right - Math.max(br, 2), r.top, Math.max(br, 2), r.height);
          break;
        case "words":
        case "text":
        case "size":
        case "weight":
          ink();
          break;
        case "align":
          ink();
          lit(
            r.left + bl + pl,
            r.top,
            r.width - bl - br - pl - pr,
            r.height,
            "near",
          );
          break;
        case "radius":
          lit(r.left, r.top, r.width, r.height, "round");
          if (layer.lastChild)
            layer.lastChild.style.setProperty(
              "border-radius",
              cs.borderTopLeftRadius,
            );
          break;
        case "shadow":
          lit(r.left - 12, r.top - 4, r.width + 24, r.height + 20, "ring");
          break;
        case "width": {
          const up = el.parentElement.getBoundingClientRect();
          lit(r.left, r.top, r.width, r.height);
          lit(r.left, r.top, up.width - (r.left - up.left), 2, "line");
          break;
        }
        case "kids":
          for (const q of kids) lit(q.left, q.top, q.width, q.height);
          break;
        case "order":
          lit(r.left, r.top, r.width, r.height);
          for (const n of [el.previousElementSibling, el.nextElementSibling]) {
            if (n) {
              const q = n.getBoundingClientRect();
              lit(q.left, q.top, q.width, q.height, "near");
            }
          }
          break;
      }
      if (i === 0) {
        const t = d.createElement("b");
        t.textContent = e.tag;
        Object.assign(t.style, {
          left: `${r.left + sx}px`,
          top: `${Math.max(0, r.top + sy - 22)}px`,
        });
        layer.append(t);
      }
    });
  }

  /* Every frame wears every hand edit, the pointed part's outline, and the eye. */
  /* Every frame's parts, marks and glow drawn again; `only`, one frame's
     document, when only its own screen changed. */
  function refresh(only) {
    // An option under the pointer shows on its part, unkept.
    // Before, held, shows every part as built.
    const shown = before
      ? parts.map((p) => ({ ...p, edit: {} }))
      : preview
        ? parts.map((p) =>
            p.key === preview.key
              ? { ...p, edit: { ...p.edit, ...preview.change } }
              : p,
          )
        : parts;
    const part = parts.find((p) => p.key === cur);
    // Each frame wears only its own option's parts.
    for (const d of only ? [only] : docs()) {
      const f = frameOf(d),
        here = f ? (p) => on(p, f) : () => false,
        mine = part && here(part) ? part : null;
      paint(d, shown.filter(here));
      glow(d, before ? null : mine, eye);
      d.querySelectorAll(".pp-on").forEach((x) => {
        x.classList.remove("pp-on");
      });
      if (mine && !before)
        find(d, part).forEach((x) => {
          x.classList.add("pp-on");
        });
      if (!point) quiet(d);
      d.documentElement.classList.toggle("pp-drawing", !!mode);
      sketch(d);
    }
  }

  /* ---- the edit panel ---------------------------------------------------------------- */

  function setCur(key) {
    cur = key;
    eye = null;
    render();
  }
  function setPoint(on) {
    point = on;
    if (on) mode = "";
    if (!on) cur = "";
    eye = null;
    render();
  }
  function setEye(e) {
    eye = e;
    // Only the row's own eye lights: Direction, Align and Justify share one kind.
    for (const b of document.querySelectorAll(".pp-eye"))
      b.classList.toggle("on", !!e && b.dataset.row === e.row);
    refresh();
  }
  function setPreview(change) {
    preview = change ? { key: cur, change } : null;
    refresh();
  }
  /* A hand edit keeps the one before it, so Undo takes back the last alone. */
  function change(key, c) {
    const p = parts.find((x) => x.key === key);
    p.past.push(p.edit);
    p.edit = { ...p.edit, ...c };
    preview = null;
    render();
  }
  function order(key, step) {
    docs().forEach(quiet);
    change(key, {
      order: (parts.find((p) => p.key === key).edit.order || 0) + step,
    });
  }
  function drop(key) {
    const p = parts.find((x) => x.key === key);
    // Its hand edits leave the frames first, then the part leaves the list.
    for (const d of docs()) paint(d, [{ ...p, edit: {} }]);
    parts = parts.filter((x) => x.key !== key);
    if (key === cur) cur = "";
    render();
  }
  // Every part and mark taken back: its hand edits leave the frames, and Point and drawing go off.
  function clear() {
    for (const d of docs())
      paint(
        d,
        parts.map((p) => ({ ...p, edit: {} })),
      );
    parts = [];
    marks = [];
    mode = "";
    point = false;
    cur = "";
    eye = null;
    preview = null;
    render();
  }
  function undo(key) {
    const p = parts.find((x) => x.key === key);
    if (!p.past.length) return;
    p.edit = p.past.pop();
    render();
  }
  function editWords(key) {
    for (const d of docs()) {
      const el = find(
        d,
        parts.find((p) => p.key === key),
      )[0];
      if (!el) continue;
      // Its words are selected whole, so typing replaces them. Return keeps
      // them, Escape takes them back. A button's space is typed, never pressed.
      const was = el.textContent || "";
      el.setAttribute("contenteditable", "true");
      el.focus();
      const range = d.createRange();
      range.selectNodeContents(el);
      d.getSelection().removeAllRanges();
      d.getSelection().addRange(range);
      const keys = (e) => {
        if (e.key === "Enter") {
          e.preventDefault();
          el.blur();
        } else if (e.key === "Escape") {
          e.preventDefault();
          el.textContent = was;
          el.blur();
        } else if (e.key === " ") {
          e.preventDefault();
          d.execCommand("insertText", false, " ");
        }
      };
      const done = () => {
        el.removeAttribute("contenteditable");
        el.removeEventListener("blur", done);
        el.removeEventListener("keydown", keys);
        if ((el.textContent || "") !== was)
          change(key, { text: el.textContent || "" });
      };
      el.addEventListener("keydown", keys);
      el.addEventListener("blur", done);
      break;
    }
  }
  // A colour's value in the frames' look, as a frame computes it.
  function resolve(name) {
    const d = docs()[0];
    if (name === "none") return "transparent";
    if (name.startsWith("typed")) return name.slice(6);
    if (!d) {
      const lit = (COLOURS.find(([n]) => n === name) || [])[1] || "";
      return /^(#|rgb)/.test(lit) ? lit : "";
    }
    const probe = d.createElement("i");
    probe.style.color = `var(--${name})`;
    d.body.append(probe);
    const c = d.defaultView.getComputedStyle(probe).color;
    probe.remove();
    return c;
  }

  // A choice list's option mark: a preview of what it sets, before it is picked.
  function mark(o) {
    if (o.corner !== undefined) {
      const i = h("i", "pp-corner");
      i.style.borderRadius = o.corner;
      return i;
    }
    if (o.lift !== undefined) {
      const i = h("i", "pp-lift");
      i.style.boxShadow = o.lift ? "0 4px 10px -2px rgba(0,0,0,.6)" : "none";
      return i;
    }
    if (o.weight) {
      const s = h("span", "pp-aa", null, "Aa");
      s.style.fontWeight = o.weight;
      return s;
    }
    if (o.swatch !== undefined) {
      const i = h("i", "pp-swatch");
      i.style.background = o.swatch;
      return i;
    }
    if (o.sample) {
      const s = h("span", "pp-aa", null, "Aa");
      s.style.fontSize = o.sample;
      return s;
    }
    if (o.bar !== undefined) {
      const i = h("i", "pp-len");
      i.style.width = `${Math.max(1, o.bar)}px`;
      return i;
    }
    return null;
  }
  /* A choice list: the value in a press, its options opened under it. Each
     option draws its own preview; one under the pointer shows on the part,
     unkept; leaving the list takes it back; a click keeps it. */
  function choice({ value, opts, cls, label, pick, show }) {
    const box = h("div", "pp-choice"),
      now = opts.find((o) => o.value === value) || { value, label: value };
    const press = h(
      "button",
      `pp-cb ${cls}`,
      {
        type: "button",
        "aria-haspopup": "listbox",
        "aria-expanded": "false",
        "aria-label": label,
      },
      mark(now),
      h("span", "pp-cl", null, now.label),
      h("span", "pp-car", null, "▾"),
    );
    let list = null;
    const away = (e) => {
      if (!box.contains(e.target)) close();
    };
    const esc = (e) => {
      if (e.key === "Escape") close();
    };
    function close() {
      if (!list) return;
      list.remove();
      list = null;
      box.classList.remove("open");
      press.setAttribute("aria-expanded", "false");
      document.removeEventListener("mousedown", away);
      document.removeEventListener("keydown", esc);
      show(null);
    }
    press.addEventListener("click", () => {
      if (list) return close();
      list = h(
        "div",
        "pp-list2",
        { role: "listbox", "aria-label": label },
        ...opts.map((o) => {
          const b = h(
            "button",
            o.value === value ? "on" : "",
            {
              type: "button",
              role: "option",
              "aria-selected": String(o.value === value),
            },
            mark(o),
            h("span", "pp-cl", null, o.label),
            o.note && h("em", null, null, o.note),
          );
          b.addEventListener("mouseenter", () => show(o.value));
          b.addEventListener("focus", () => show(o.value));
          b.addEventListener("click", () => {
            close();
            pick(o.value);
          });
          return b;
        }),
      );
      list.addEventListener("mouseleave", () => show(null));
      box.append(list);
      box.classList.add("open");
      press.setAttribute("aria-expanded", "true");
      document.addEventListener("mousedown", away);
      document.addEventListener("keydown", esc);
    });
    box.append(press);
    return box;
  }

  /* The edit panel, in the terms every design tool uses: Padding, Margin,
     Colour, Typography, Shape, Layout. Each row: its eye, its name, its
     control. Direction, Align and Justify show on a part holding parts
     alone. A value comes from my look wherever one exists. */
  function panel(part) {
    const e = part.edit,
      w = part.was;
    const changed = (k) => e[k] != null && e[k] !== w[k];
    const show = (k) => (x) => setPreview(x == null ? null : { [k]: x });
    // A step's keys all take its one value: Vertical sets top and bottom.
    const showAll = (ks) => (x) =>
      setPreview(x == null ? null : Object.fromEntries(ks.map((k) => [k, +x])));
    const set = (c) => change(part.key, c);
    // The eye, hovered, or pressed on a touch screen, lights what its value changes.
    const eyeOf = (kind, tag) => {
      const name = tag.split(" · ")[0],
        on = !!eye && eye.row === name,
        it = { kind, tag, row: name };
      const b = h("button", `pp-eye${on ? " on" : ""}`, {
        type: "button",
        "aria-label": `Show what ${name} changes`,
        "aria-pressed": String(on),
      });
      b.dataset.row = name;
      b.innerHTML = EYE;
      b.addEventListener("mouseenter", () => setEye(it));
      b.addEventListener("mouseleave", () => setEye(null));
      b.addEventListener("focus", () => setEye(it));
      b.addEventListener("blur", () => setEye(null));
      b.addEventListener("click", () =>
        setEye(eye && eye.row === name ? null : it),
      );
      return b;
    };
    const row = (kind, name, tag, control, why, nil) =>
      h(
        "div",
        `pp-r${nil ? " nil" : ""}`,
        null,
        eyeOf(kind, `${name.toLowerCase()} · ${tag}`),
        h("span", "pp-k", null, name),
        h("div", "pp-c", null, control),
        why && h("span", "pp-why", null, why),
      );
    /* A spacing row: its keys, as ['pt', 'pb'] for Vertical, all set to one
       value; its eye's kind; its name, as the row reads it. */
    const step = (ks, kind, name) => {
      const k = ks[0],
        v = e[k] != null ? e[k] : w[k],
        off = v % UNIT !== 0;
      const opts = STEPS.map(([px, n]) => ({
        value: String(px),
        label: String(px),
        bar: px,
        note: n ? `used ${n}×` : "none",
      }));
      if (!STEPS.some(([px]) => px === v))
        opts.push({
          value: String(v),
          label: String(v),
          bar: v,
          note: off ? `off my ${UNIT}px unit` : "not saved",
        });
      opts.sort((a, b) => +a.value - +b.value);
      if (k === "between" && w.flow === "none")
        return row(
          kind,
          name,
          "nothing to space",
          h("span", "dim", null, "—"),
          "Holds fewer than two parts.",
          true,
        );
      const why =
        k !== "between"
          ? undefined
          : w.flow === "spread"
            ? "Spread across its row: shows once the row is full."
            : w.flow === "table"
              ? "Between its rows."
              : undefined;
      const to = (x) => set(Object.fromEntries(ks.map((key) => [key, x])));
      const less = h(
        "button",
        null,
        { type: "button", "aria-label": `Less ${name.toLowerCase()}` },
        "−",
      );
      const more = h(
        "button",
        null,
        { type: "button", "aria-label": `More ${name.toLowerCase()}` },
        "+",
      );
      less.addEventListener("click", () =>
        to(Math.max(0, Math.ceil(v / UNIT) * UNIT - UNIT)),
      );
      more.addEventListener("click", () =>
        to(Math.floor(v / UNIT) * UNIT + UNIT),
      );
      return row(
        kind,
        name,
        `${v}px`,
        h(
          "div",
          "pp-stp",
          null,
          less,
          choice({
            value: String(v),
            opts,
            cls: (ks.some(changed) ? "ch" : "") + (off ? " off" : ""),
            label: name,
            pick: (x) => to(+x),
            show: showAll(ks),
          }),
          more,
        ),
        why,
      );
    };
    /* Padding or margin: Vertical and Horizontal, or each of four sides
       when the part was built with them apart. */
    const box = ([t, r, b, l], kind) =>
      w[t] === w[b] && w[l] === w[r]
        ? [step([t, b], kind, "Vertical"), step([l, r], kind, "Horizontal")]
        : [
            step([t], kind, "Top"),
            step([b], kind, "Bottom"),
            step([l], kind, "Left"),
            step([r], kind, "Right"),
          ];
    const colour = (k, name) => {
      const v = e[k] || w[k];
      const opts = [
        { value: "none", label: "none", swatch: "transparent" },
        ...COLOURS.map(([n]) => ({ value: n, label: n, swatch: resolve(n) })),
      ];
      if (!COLOURS.some(([n]) => n === v) && v !== "none")
        opts.unshift({
          value: v,
          label: v,
          note: "outside my look",
          swatch: resolve(v),
        });
      return row(
        k,
        name,
        v,
        choice({
          value: v,
          opts,
          cls: changed(k) ? "ch" : v.startsWith("typed") ? "off" : "",
          label: `${name} colour`,
          pick: (x) => set({ [k]: x }),
          show: show(k),
        }),
      );
    };
    const size = e.size || w.size,
      weight = e.weight || w.weight,
      radius = e.radius || w.radius,
      shadow = e.shadow || w.shadow;
    const align = e.align || w.align;
    const sizes = SIZES.map(([sz, v]) => ({
      value: sz,
      label: sz,
      note: v,
      sample: v.split(" / ")[0],
    }));
    if (!SIZES.some(([sz]) => sz === w.size))
      sizes.unshift({ value: w.size, label: w.size, note: "outside my look" });
    const weights = WEIGHTS.map(([n, c]) => ({
      value: n,
      label: `${n} ${WEIGHT_NAME[n] || ""}`.trim(),
      note: `used ${c}×`,
      weight: n,
    }));
    if (!WEIGHTS.some(([n]) => n === weight))
      weights.unshift({
        value: weight,
        label: weight,
        note: "not used",
        weight,
      });
    const radii = RADII.map(([n, v]) => ({
      value: n,
      label: n,
      note: v,
      corner: v,
    }));
    if (!RADII.some(([n]) => n === radius))
      radii.unshift({
        value: radius,
        label: radius,
        note: "outside my look",
        corner: radius.slice(6),
      });
    // A press changing nothing greys out, its reason on its title and under its row.
    const pills = (items) => {
      const out = h("span", "pills");
      for (const [k, label, on, go, why] of items) {
        const b = h("button", on ? "on" : "", {
          type: "button",
          "aria-label": k,
        });
        if (label.startsWith("<")) b.innerHTML = label;
        else b.textContent = label;
        if (why) {
          b.disabled = true;
          b.title = why;
        } else b.addEventListener("click", go);
        out.append(b);
      }
      return out;
    };
    const greyed = (items) =>
      items
        .map((i) => i[4])
        .filter(Boolean)
        .join(" ") || undefined;
    // A row of choices, its current one on; a press back to the part's own value is no hand edit.
    const choose = (k, name, list) => {
      const v = e[k] || w[k],
        items = list.map(([value, label, why]) => [
          `${name} ${label}`,
          label,
          v === value,
          () => set({ [k]: value }),
          why,
        ]);
      return row(
        k === "sides" ? "edge" : k === "hide" ? "fill" : "kids",
        name,
        v,
        pills(items),
        greyed(items),
      );
    };
    const fills = !e.width && w.fills,
      hugs = !e.width && w.hugs;
    const widthItems = [
      [
        "Width fill",
        "Fill",
        e.width === "fill",
        () => set({ width: "fill" }),
        fills ? "Already fills its row." : "",
      ],
      [
        "Width hug",
        "Hug",
        e.width === "hug",
        () => set({ width: "hug" }),
        hugs ? "Already as wide as its content." : "",
      ],
      ["Width as built", "As built", !e.width, () => set({ width: undefined })],
    ];
    const maxes = [
      { value: "none", label: "none", note: "as wide as its row" },
      ...COLUMNS.map(([n, v]) => ({ value: n, label: n, note: v })),
    ];
    if (!maxes.some((o) => o.value === w.max))
      maxes.unshift({ value: w.max, label: w.max, note: "outside my look" });
    const one = w.kids < 2 ? "Holds one part: nothing to arrange." : "";
    const layout = w.holds
      ? [
          choose("dir", "Direction", [
            ["row", "Row", one],
            ["column", "Column", one],
          ]),
          choose("items", "Align", [
            ["start", "Start"],
            ["centre", "Centre"],
            ["end", "End"],
            ["stretch", "Stretch"],
          ]),
          choose("justify", "Justify", [
            ["start", "Start"],
            ["centre", "Centre"],
            ["end", "End"],
            ["space between", "Space between"],
          ]),
        ]
      : [];
    const n = changes(part);
    const close = h(
      "button",
      "pp-x",
      { type: "button", "aria-label": "Close the edit panel" },
      "×",
    );
    close.addEventListener("click", () => {
      cur = "";
      eye = null;
      render();
    });
    const back = h(
      "button",
      "pp-undo",
      { type: "button", title: "Takes back the last hand edit" },
      "Undo",
    );
    back.disabled = !part.past.length;
    back.addEventListener("click", () => undo(part.key));
    // Held, Before shows the variation as built; let go, every hand edit returns.
    const hold = h(
      "button",
      "pp-before",
      {
        type: "button",
        title: "Hold to see the variation without your hand edits",
      },
      "Hold: before",
    );
    hold.disabled = !edits();
    hold.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      setBefore(true);
    });
    for (const ev of ["pointerup", "pointerleave", "pointercancel"])
      hold.addEventListener(ev, () => setBefore(false));
    hold.addEventListener("contextmenu", (e) => e.preventDefault());
    const at = pinned(part);
    const bigger = h(
      "button",
      "pp-climb",
      { type: "button", title: "Pin the part holding this one" },
      "↑ Bigger",
    );
    const smaller = h(
      "button",
      "pp-climb",
      { type: "button", title: "Pin the first part inside this one" },
      "↓ Smaller",
    );
    bigger.disabled = !(at && outer(at.el));
    smaller.disabled = !(at && inner(at.el));
    bigger.addEventListener("click", () => climb(part.key, true));
    smaller.addEventListener("click", () => climb(part.key, false));
    return h(
      "div",
      "pp-panel",
      null,
      h(
        "div",
        "pp-ph",
        null,
        h("b", null, null, part.key),
        h("span", "dim", null, part.code),
        close,
      ),
      h("div", "pp-climbs", null, bigger, smaller),
      h(
        "div",
        "pp-sec",
        null,
        h("h3", null, null, "Padding"),
        ...box(PAD, "inside"),
      ),
      h(
        "div",
        "pp-sec",
        null,
        h("h3", null, null, "Margin"),
        ...box(MAR, "outside"),
      ),
      h(
        "div",
        "pp-sec",
        null,
        h("h3", null, null, "Colour"),
        colour("words", "Text"),
        colour("fill", "Background"),
        colour("edge", "Border"),
        choose("sides", "Border sides", [
          ["all", "All"],
          ["top", "Top"],
          ["bottom", "Bottom"],
          ["left", "Left"],
          ["right", "Right"],
          ["none", "None"],
        ]),
      ),
      h(
        "div",
        "pp-sec",
        null,
        h("h3", null, null, "Typography"),
        row(
          "size",
          "Size",
          size,
          choice({
            value: size,
            opts: sizes,
            cls: changed("size")
              ? "ch"
              : w.size.startsWith("typed")
                ? "off"
                : "",
            label: "Font size",
            pick: (x) => set({ size: x }),
            show: show("size"),
          }),
        ),
        row(
          "weight",
          "Weight",
          weight,
          choice({
            value: weight,
            opts: weights,
            cls: changed("weight") ? "ch" : "",
            label: "Font weight",
            pick: (x) => set({ weight: x }),
            show: show("weight"),
          }),
        ),
        row(
          "align",
          "Text align",
          align,
          pills(
            ["left", "centre", "right"].map((a) => [
              `Text align ${a}`,
              bars(a),
              align === a,
              () => set({ align: a }),
            ]),
          ),
        ),
        row(
          "text",
          "Text",
          "its words",
          w.leaf
            ? pills([
                ["Edit text", "Edit text", false, () => editWords(part.key)],
              ])
            : h("span", "dim", null, "Set by its parts."),
        ),
      ),
      h(
        "div",
        "pp-sec",
        null,
        h("h3", null, null, "Shape"),
        row(
          "radius",
          "Radius",
          radius,
          choice({
            value: radius,
            opts: radii,
            cls: changed("radius")
              ? "ch"
              : radius.startsWith("typed")
                ? "off"
                : "",
            label: "Corner radius",
            pick: (x) => set({ radius: x }),
            show: show("radius"),
          }),
        ),
        row(
          "shadow",
          "Shadow",
          shadow,
          choice({
            value: shadow,
            label: "Shadow",
            cls: changed("shadow") ? "ch" : "",
            opts: [
              { value: "none", label: "none", lift: false },
              {
                value: "elevation",
                label: "elevation",
                note: "my one shadow",
                lift: true,
              },
            ],
            pick: (x) => set({ shadow: x }),
            show: show("shadow"),
          }),
        ),
      ),
      h(
        "div",
        "pp-sec",
        null,
        h("h3", null, null, "Layout"),
        row(
          "width",
          "Width",
          `${e.width || "as built"} · ${w.measured}px`,
          pills(widthItems),
          greyed(widthItems),
        ),
        row(
          "width",
          "Max width",
          e.max || w.max,
          choice({
            value: e.max || w.max,
            opts: maxes,
            cls: changed("max") ? "ch" : w.max.startsWith("typed") ? "off" : "",
            label: "Max width",
            pick: (x) => set({ max: x }),
            show: show("max"),
          }),
        ),
        ...layout,
        step(["between"], "between", "Gap"),
        row(
          "order",
          "Order",
          "its neighbours",
          pills([
            ["Move up", "↑ Up", false, () => order(part.key, -1)],
            ["Move down", "↓ Down", false, () => order(part.key, 1)],
          ]),
        ),
        choose("hide", "Hide", [
          ["shown", "Shown"],
          ["hidden", "Hidden"],
        ]),
      ),
      h(
        "div",
        "pp-pf",
        null,
        h(
          "span",
          "dim",
          null,
          n ? `${count(n, "hand edit")}, unsent` : "No hand edit yet",
        ),
        hold,
        back,
      ),
    );
  }

  /* ---- the pointed parts, the line, Send ------------------------------------------------ */

  /* The line's parts: each pointed part with its code, its variation and
     look, its situation and its hand edits; then each mark. */
  const line = () =>
    [
      ...parts.map(
        (p) =>
          `[${p.key} · ${p.code} · ${optName(p)}${placed(p) ? ` · ${placed(p)}` : ""}]${said(p) ? ` ${said(p)}` : ""}`,
      ),
      ...marks.map(markSaid),
    ].join(". ");
  function markCards(chip) {
    return marks.map((m, i) => {
      const x = h(
        "button",
        null,
        { type: "button", "aria-label": `Drop ${m.kind} ${i + 1}` },
        "×",
      );
      x.addEventListener("click", (e) => {
        e.stopPropagation();
        dropMark(i);
      });
      const name = `${m.kind === "box" ? "Box" : "Arrow"} ${i + 1}`;
      return chip
        ? h(
            "span",
            "pp-part pp-mk",
            null,
            h("b", null, null, name),
            h("span", "dim", null, m.said),
            x,
          )
        : h(
            "div",
            "pp-card pp-mk",
            null,
            h("div", "pp-card-h", null, h("b", null, null, name), x),
            h("div", "dim", null, m.head),
            h("div", "pp-said", null, m.said),
          );
    });
  }
  /* The pointed parts, once: as cards in the panel's Edit tab; on a
     phone, whose panel lies over the page, as chips in the feedback bar. */
  function renderParts() {
    const box = $("parts");
    box.replaceChildren(
      ...(touch ? markCards(true) : []),
      ...(touch ? parts : []).map((p) => {
        const x = h(
          "button",
          null,
          { type: "button", "aria-label": `Drop ${p.key}` },
          "×",
        );
        x.addEventListener("click", (e) => {
          e.stopPropagation();
          drop(p.key);
        });
        const chip = h(
          "span",
          `pp-part${p.key === cur ? " on" : ""}`,
          null,
          h("b", null, null, p.key),
          changes(p) ? h("span", "dim", null, said(p)) : null,
          x,
        );
        chip.addEventListener("click", () => {
          point = true;
          setCur(p.key);
        });
        return chip;
      }),
    );
    $("st").textContent = parts.length
      ? count(parts.length, "pointed part") +
        (edits() ? ` · ${count(edits(), "hand edit")}` : "")
      : "";
    const list = $("parts-list");
    if (!list) return;
    if (!parts.length && !marks.length) {
      list.replaceChildren(
        h(
          "p",
          "pp-none",
          null,
          "Press Point, then click a part. Or box an area, or draw an arrow.",
        ),
      );
      return;
    }
    list.replaceChildren(
      h(
        "div",
        "pp-list",
        null,
        ...markCards(false),
        ...parts.map((p) => {
          const x = h(
            "button",
            null,
            { type: "button", "aria-label": `Drop ${p.key}` },
            "×",
          );
          x.addEventListener("click", (e) => {
            e.stopPropagation();
            drop(p.key);
          });
          const card = h(
            "div",
            `pp-card${p.key === cur ? " on" : ""}`,
            null,
            h("div", "pp-card-h", null, h("b", null, null, p.key), x),
            h("div", "dim", null, `${optName(p)} · ${p.code} · ${placed(p)}`),
            changes(p)
              ? h(
                  "div",
                  "pp-said",
                  null,
                  ...said(p)
                    .split("; ")
                    .map((s) => h("div", null, null, s)),
                )
              : null,
          );
          card.addEventListener("click", () => {
            point = true;
            setCur(p.key);
          });
          return card;
        }),
      ),
    );
  }
  function renderPanel() {
    const part = parts.find((p) => p.key === cur),
      box = touch ? $("sheet") : $("panel");
    box.replaceChildren(
      ...(part
        ? [panel(part)]
        : !touch
          ? [
              h("h2", "pp-h", null, "Edit"),
              h("p", "pp-none", null, "Point at a part to edit it here."),
            ]
          : []),
    );
  }
  /* Everything the parts and edits show, then the head's tools; the
     proto-line event tells prototype.js the line may have changed. */
  function render() {
    $("point").classList.toggle("on", point);
    $("box").classList.toggle("on", mode === "box");
    $("arrow").classList.toggle("on", mode === "arrow");
    renderParts();
    renderPanel();
    refresh();
    dispatchEvent(new Event("proto-line"));
  }

  window.studio = { line, clear };

  document.addEventListener(
    "load",
    (e) => {
      if (e.target.tagName === "IFRAME" && e.target.closest("#stage"))
        hook(e.target);
    },
    true,
  );
  document.addEventListener("click", (e) => {
    if (e.target.closest("#point")) setPoint(!point);
    // Box and Arrow: each draws its mark on a frame, by a drag.
    else if (e.target.closest("#box")) setMode("box");
    else if (e.target.closest("#arrow")) setMode("arrow");
  });
  // The zoom inside the frames moved: each mark is placed again.
  addEventListener("proto-zoomed", () => refresh());

  live.ready(() => {
    read();
    if (touch) $("pbar").prepend(h("div", "pp-sheet", { id: "sheet" }));
    render();
    frames().forEach(hook);
  });
  /* A part or mark whose variation is gone, removed or locked out, goes
     too, never silently: the page says how many went, and from where. */
  function prune() {
    const gone = (x) => !(x.k in (D.VARIATIONS || {}));
    const lost = [...parts.filter(gone), ...marks.filter(gone)];
    if (!lost.length) return;
    parts = parts.filter((p) => !gone(p));
    marks = marks.filter((m) => !gone(m));
    if (cur && !parts.some((p) => p.key === cur)) cur = "";
    const from = [...new Set(lost.map(optName))].join(", ");
    live.said(
      `${count(lost.length, "pointed part or mark")} went with ${from}: that variation is gone.`,
    );
  }
  live.drawn(() => {
    read();
    prune();
    render();
  });
})();
