/* prototype.js — the subject's page: show, compare and pick variations and looks, and send my messages. */
(() => {
  /* Live redraws keep this device's drafts, picks and view. A newer round resets
     picks, leaving drafts and hand edits on their drawings. Since this script
     draws the frames it owns sizing. Studio owns the marks inside them. */
  const $ = (id) => document.getElementById(id);
  const all = (q, root = document) => [...root.querySelectorAll(q)];
  const join = (...parts) => parts.filter(Boolean).join(" · ");
  const unique = (xs) => [...new Set(xs)];
  const P = window.protoRead;
  function el(tag, cls, ...children) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (children.length) node.append(...children);
    return node;
  }
  const div = (cls, ...kids) => el("div", cls, ...kids);
  const span = (cls, ...kids) => el("span", cls, ...kids);
  function mark(button, on) {
    button.classList.toggle("on", on);
    button.setAttribute("aria-pressed", String(on));
  }
  function panel(id, visible, name) {
    $(id).hidden = !visible;
    const toggle = $(`${id}-tog`);
    mark(toggle, visible);
    toggle.title = `${visible ? "Close" : "Open"} the ${name}`;
  }
  const listen = document.addEventListener.bind(document);
  const touch = () => matchMedia("(hover:none) and (pointer:coarse)").matches;
  const CHECK =
    '<svg viewBox="0 0 14 14" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" ' +
    'stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 7.5l3 3 6-7"/></svg>';
  // A phone's stage padding, which its frames fit inside.
  const PADDING = 24;
  /* A Mac's strip, as prototype.css sets it: `pad` the stage's padding on
     each side, `cap` a frame's caption with its gap. */
  const STRIP = { pad: 16, cap: 22 };
  const D = { BASE: "/proto/", VARIATIONS: {} };
  // On my phone the panel covers the stage, but opened alone it stands under it.
  const covers = () => touch() && !D.ALONE;
  let cur = "",
    pick = "",
    inView = "",
    compare = [],
    lk = {};
  let who = "",
    step = "",
    look = "light";
  let tab = "review",
    open = true,
    galleryAs = "All variations",
    diffOn = false;
  let sent = false,
    typing = false,
    held = "",
    shown = "",
    galleryKey = "";
  let high = 0;
  // Only a newer round resets picks. A truncated file can reappear.
  const newest = () => parseInt(D.FIRST, 10) || 0;
  const gen = (k) => k.split("/")[0];
  const keys = () =>
    Object.keys(D.VARIATIONS).filter((k) => gen(k) === gen(cur));
  const studio = () => window.studio || { line: () => "", clear: () => {} };
  const gName = (k) => `G${k.replace("/", " · ")}`;
  const looksOf = (k) => D.VARIATIONS[k]?.looks || [];
  const groups = (k) =>
    unique(looksOf(k).flatMap((l) => (l.group ? [String(l.group)] : [])));
  const chosen = () =>
    groups(pick)
      .map((g) => `${g}:${lk[`${pick}|${g}`] || ""}`)
      .join(",");
  // Grouped looks compete. Ungrouped sections stay together on the page.
  const optionsOf = (k) =>
    groups(k).length ? looksOf(k).map((l) => String(l.n)) : [""];
  const findLook = (k, n) => looksOf(k).find((l) => String(l.n) === n);
  function shownOf() {
    const options = optionsOf(cur);
    return options.includes(inView) ? inView : options[0];
  }
  // Ticks name options (7/v2|3), From names each drawing once (7/v2).
  const ticked = () => (compare.length > 1 ? compare : [`${cur}|${shownOf()}`]);
  const tickedKeys = () => unique(ticked().map((t) => t.split("|")[0])).sort();
  // A redraw can remove a look from a comparison while keeping its drawing.
  function things() {
    return ticked().flatMap((t) => {
      const [k, n] = t.split("|"),
        v = D.VARIATIONS[k];
      if (!v?.route) return [];
      const l = findLook(k, n);
      return [{ k, v, l, n: l ? n : "" }];
    });
  }

  // A walk the generation in view no longer holds starts over on its first step.
  function settle() {
    ({ who, step } = P.standing(D.WALKS[gen(cur)], { who, step }));
  }
  function address(r, show) {
    const q = new URLSearchParams({ who });
    if (step) q.set("step", step);
    if (show) q.set("show", show);
    q.set("look", look);
    return `${r}?${q}`;
  }
  const stageFrames = () => all("#stage iframe");
  const frameAddress = ({ r, show }) => address(r, show);
  function frame(size, { k, v, l, n }) {
    const cap = div("pp-cap"),
      box = div("pp-fw"),
      f = el("iframe");
    if (l) cap.append(span(l.group ? "chip g" : "chip", join(l.group, n)));
    cap.append(span("", join(gName(k), l?.title || v.direction)));
    box.dataset.size = size;
    const label = P.label(size);
    f.title = join(label, l ? `look ${n}` : "", who, step);
    Object.assign(f.dataset, { r: v.route, show: n });
    box.append(f, span("pp-w", label));
    const item = div("pp-frame", cap, box);
    // Studio ties parts and marks to this particular option.
    Object.assign(item.dataset, { k, n });
    if (l?.group) item.dataset.g = l.group;
    return item;
  }
  const savedLayout = localStorage.getItem("proto-layout");
  let layout = ["row", "grid", "column"].includes(savedLayout)
    ? savedLayout
    : "row";
  function strip(options, sizes) {
    // Compare options within each size, or sizes for a single option.
    const rows =
      options.length > 1
        ? sizes.map((s) => options.map((o) => frame(s, o)))
        : [sizes.map((s) => frame(s, options[0]))];
    const line = (cells) => div("pp-line", ...cells);
    if (layout === "column")
      return rows[0].map((_, i) => line(rows.map((r) => r[i])));
    if (layout === "row") return rows.map(line);
    return rows.flatMap((r) =>
      r.flatMap((_, i) => (i % 2 ? [] : [line(r.slice(i, i + 2))])),
    );
  }
  // A theme change navigates existing frames. Other changes rebuild the strip.
  function stageKey(options) {
    const pages = options.map(({ v, n }) => [v.route, n, v.looks]);
    const view = [who, step, layout];
    return JSON.stringify([touch(), pages, P.picked(), view]);
  }
  function draw() {
    settle();
    const stage = $("stage"),
      options = things();
    if (!options.length) {
      shown = "";
      const reason = D.VARIATIONS[cur]?.direction || "";
      stage.replaceChildren(div("stub", `The file is gone. ${reason}`));
      return;
    }
    const key = stageKey(options);
    if (key !== shown || !stage.firstChild) {
      shown = key;
      stage.classList.toggle("strip", !touch());
      stage.dataset.layout = layout;
      stage.replaceChildren(...strip(options, P.picked()));
    }
    // A page can move itself without changing src. data-at tracks where it stands.
    for (const f of stageFrames()) {
      const d = f.dataset,
        src = frameAddress(d);
      if (d.at === src) continue;
      delete d.loaded;
      d.at = src;
      f.src = src;
    }
    soon();
    fitFrames();
  }
  function loaded({ target: f }) {
    if (!f.matches?.("#stage iframe[data-at]")) return;
    f.dataset.loaded = "1";
    soon();
    fillGallery();
  }
  listen("load", loaded, true);

  const holds = (steps, s) =>
    steps?.some((x) => x.ways.some((way) => way.screens.includes(s)));
  // The way in view, and the same one in a language: "Saved · English" is "Saved · Spanish" too.
  function spoken() {
    const here = (way) => way.screens.includes(step),
      ways = D.WALKS[gen(cur)][who].find((x) => x.ways.some(here))?.ways || [],
      now = ways.find(here),
      name = (to) => now?.name.replace(/\b(English|Spanish)\b/, to),
      as = (to) =>
        name(to)?.includes(to) && ways.find((way) => way.name === name(to));
    return { now, as };
  }
  // A page's own button moved it, "at": the page says where, and is never loaded again for it. A link asks for a
  // step, "open", loaded as a row's press loads it. One to a page not drawn says so.
  addEventListener("message", (e) => {
    if (e.origin !== location.origin) return;
    const f = stageFrames().find((one) => one.contentWindow === e.source);
    if (!f) return;
    const does = e.data?.proto;
    if (does === "said") return live.said(String(e.data.words));
    if (does !== "at" && does !== "open") return;
    const walk = D.WALKS[gen(cur)],
      s = String(e.data.step);
    const people = [e.data.who, who, ...Object.keys(walk)];
    const next = people.find((name) => holds(walk[name], s));
    if (!next || (s === step && next === who)) return;
    who = next;
    step = s;
    if (does === "at") {
      f.dataset.at = frameAddress(f.dataset);
      shown = stageKey(things());
    }
    changed();
  });

  // Match siblings by tag and text, then tag within gaps. An inserted
  // block must not make all following parts appear different.
  let timer = 0;
  const inherited = ["color", "fontSize", "fontWeight", "textAlign"];
  const props = inherited.concat(
    "backgroundColor borderTopColor borderTopWidth borderRadius paddingTop paddingRight paddingBottom paddingLeft marginTop marginBottom gap display".split(
      " ",
    ),
  );
  const DIFF_CSS =
    ".pp-diff{outline:3px solid #f59e0b!important;outline-offset:1px}" +
    ".pp-only{outline:3px dashed #f59e0b!important;outline-offset:1px}";
  const partsIn = (node) =>
    [...node.children].filter(
      (c) =>
        !/^(SCRIPT|STYLE|LINK|META)$/.test(c.tagName) &&
        !c.id?.startsWith("pp-"),
    );
  // The index pairs of the longest in-order run that the keys of xs and ys share.
  function longestCommon(xs, ys) {
    const n = xs.length,
      m = ys.length,
      len = Array.from({ length: n + 1 }, () => new Uint32Array(m + 1));
    for (let i = n - 1; i >= 0; i--)
      for (let j = m - 1; j >= 0; j--)
        len[i][j] =
          xs[i] === ys[j]
            ? len[i + 1][j + 1] + 1
            : Math.max(len[i + 1][j], len[i][j + 1]);
    const out = [];
    for (let i = 0, j = 0; i < n && j < m; )
      if (xs[i] === ys[j]) out.push([i++, j++]);
      else if (len[i + 1][j] >= len[i][j + 1]) i++;
      else j++;
    return out;
  }
  const wholeText = (e) =>
    `${e.localName}|${e.textContent.replace(/\s+/g, " ").trim()}`;
  function* align(xs, ys, by = wholeText) {
    const pairs = longestCommon(xs.map(by), ys.map(by));
    let i = 0,
      j = 0;
    for (const [a, b] of [...pairs, [xs.length, ys.length]]) {
      if (by === wholeText && i < a && j < b) {
        yield* align(xs.slice(i, a), ys.slice(j, b), (e) => e.localName);
      } else {
        while (i < a) yield [xs[i++], null];
        while (j < b) yield [null, ys[j++]];
      }
      if (a < xs.length) yield [xs[a], ys[b]];
      i = a + 1;
      j = b + 1;
    }
  }
  const ownText = (e) =>
    [...e.childNodes]
      .filter((n) => n.nodeType === 3)
      .map((n) => n.textContent.trim())
      .join(" ");
  const styleOf = (e) => e.ownerDocument.defaultView.getComputedStyle(e);
  function markWithin(a, b, above = []) {
    for (const [x, y] of align(partsIn(a), partsIn(b))) {
      if (!x || !y) {
        (x || y).classList.add("pp-only");
        continue;
      }
      const sx = styleOf(x),
        sy = styleOf(y);
      const own = props.filter((k) => sx[k] !== sy[k]);
      // An inherited difference counts only where it starts.
      if (
        ownText(x) !== ownText(y) ||
        own.some((k) => !inherited.includes(k) || !above.includes(k))
      ) {
        for (const node of [x, y]) node.classList.add("pp-diff");
      }
      markWithin(x, y, own);
    }
  }
  function differences() {
    const first = new Map();
    for (const f of all("#stage .pp-line iframe")) {
      const d = f.contentDocument;
      if (!d?.head) continue;
      for (const e of all(".pp-diff, .pp-only", d))
        e.classList.remove("pp-diff", "pp-only");
      if (!d.getElementById("pp-diff-css")) {
        const css = d.createElement("style");
        css.id = "pp-diff-css";
        css.textContent = DIFF_CSS;
        d.head.append(css);
      }
      if (!diffOn || compare.length < 2) continue;
      const size = f.closest(".pp-fw").dataset.size;
      if (!first.has(size)) first.set(size, d.body);
      else if (d.body && first.get(size)) markWithin(first.get(size), d.body);
    }
  }
  // React can draw after load.
  function soon() {
    clearTimeout(timer);
    timer = setTimeout(differences, 600);
  }
  function fitFrames() {
    const stage = $("stage");
    if (!stage.classList.contains("strip")) {
      // Phone frames share their line's width, never enlarging phone sizes.
      for (const line of all(".pp-line", stage)) {
        const boxes = all(".pp-fw", line),
          room =
            (stage.clientWidth - PADDING - STRIP.pad * (boxes.length - 1)) /
            boxes.length;
        for (const box of boxes) {
          const s = P.sizeOf(box.dataset.size),
            scale = room / s.w;
          P.size(
            box,
            s.key,
            Math.max(0.05, s.phone ? Math.min(1, scale) : scale),
          );
        }
      }
      return;
    }
    // At most two rows share the height. Column gets the whole stage.
    const lines = all(".pp-line", stage),
      { pad, cap } = STRIP;
    const w = stage.clientWidth - 2 * pad,
      h = stage.clientHeight - 2 * pad;
    const high = layout === "column" || lines.length < 2 ? h : (h - pad) / 2;
    for (const line of lines)
      P.fitRow(all(".pp-fw", line), w, high - cap, pad, fitFrames);
  }
  function thumb(k, n, size) {
    const v = D.VARIATIONS[k],
      l = findLook(k, n);
    // The tick sits in the picture: a caption wider than it would carry a thumb's corner outside.
    const pic = el("img"),
      box = div("pp-fw waits", pic, span("pp-tick"));
    pic.alt = "";
    // Fills don't need their own still. File stamps invalidate stale ones.
    const of = address(v.route, n, "");
    const q = new URLSearchParams({ of, size, at: D.STAMPS[k] });
    pic.dataset.still = `${D.BASE}still?${q}`;
    pic.onload = () => box.classList.remove("waits");
    const cap = span(
      "pp-tcap rows",
      span("", join(k.split("/")[1], l && l.group, l && n)),
      l ? span("", l.title) : span("said", v.direction),
    );
    const t = div("pp-thumb", box, cap);
    Object.assign(t.dataset, { k, n });
    t.title = "Click to show it, click again to take it off";
    return t;
  }
  function fillGallery() {
    // Big frames load first. Retry a missing picture only when another lands.
    if ($("stage").querySelector("iframe:not([data-loaded])")) return;
    for (const p of all("#gallery:not([hidden]) .waits img")) {
      const src = `${p.dataset.still}&drawn=${D.DRAWN}`;
      if (p.getAttribute("src") !== src) p.src = src;
    }
  }
  function paintGallery() {
    for (const b of all("#gallery-as button"))
      b.classList.toggle("on", b.dataset.v === galleryAs);
    $("gallery-sw").querySelector(".pp-now").textContent = galleryAs;
    $("gallery").hidden = galleryAs === "Hidden";
    if (galleryAs === "Hidden") return;
    const every = galleryAs === "All variations",
      ks = keys().filter((k) => D.VARIATIONS[k].route && (every || k === cur)),
      size = P.picked()[0];
    const pages = ks.map((k) => {
      const { route, direction, looks } = D.VARIATIONS[k];
      return [route, D.STAMPS[k], direction, looks];
    });
    const key = JSON.stringify([pages, size, who, step, look]);
    if (key !== galleryKey) {
      galleryKey = key;
      const run = div("pp-run", span("pp-run-lab", `G${gen(cur)}`));
      for (const k of ks)
        for (const n of optionsOf(k)) run.append(thumb(k, n, size));
      $("gallery").replaceChildren(run);
    }
    fillGallery();
    const showing = ticked();
    for (const t of all("#gallery .pp-thumb")) {
      const { k, n } = t.dataset,
        on = showing.includes(`${k}|${n}`);
      t.classList.toggle("view", on);
      t.querySelector(".pp-tick").classList.toggle("on", on);
    }
  }

  /* A company's circle, its gradients under ids of their own: a hidden
     copy's would paint nothing. */
  let copies = 0;
  function circle(co) {
    copies += 1;
    const t = el("template");
    t.innerHTML = (D.CIRCLES[co] || "").replace(
      /lobe-icons-[\w-]+/g,
      (id) => `${id}-c${copies}`,
    );
    return t.content;
  }
  function wear() {
    const badges =
      ".pk-card > .pk-row:first-child, .pp-frame .pp-cap, .pp-thumb";
    for (const at of all(badges)) {
      const k = at.closest("[data-k]").dataset.k,
        { n, co, by } = D.VARIATIONS[k]?.drew || {},
        said = join(n && `Session ${n}`, by),
        was = at.querySelector(".by");
      if ((was?.title || "") === said) continue;
      was?.remove();
      if (!said) continue;
      const b = span("by", circle(co), n || (co ? "" : by));
      b.title = said;
      at.insertBefore(b, at.querySelector(".pk-pick"));
    }
  }
  // A frame preloaded while hidden only learns its size when shown.
  let wide = 0;
  const sized = new ResizeObserver((entries) => {
    for (const { target } of entries) {
      if (target.id === "stage") fitFrames();
      else if (target.clientWidth !== wide) {
        wide = target.clientWidth;
        fit();
      }
    }
  });
  function paintPane() {
    panel("pane", open, "panel");
    for (const b of all("#tabs [data-tab]"))
      b.classList.toggle("on", b.dataset.tab === tab);
    for (const t of all(".pk-tab")) t.hidden = t.id !== `tab-${tab}`;
  }
  const pickedLook = ({ k, g, n }) => !!g && lk[`${k}|${g}`] === n;
  // The look a phone's bar picks: the one I picked if it shows, else the last shown, as Proposed beside Today.
  function barLook() {
    const here = things().filter(({ k, l }) => k === cur && l?.group);
    const mine = here.find(({ k, l, n }) => pickedLook({ k, g: l.group, n }));
    return (mine || here.at(-1))?.l;
  }
  function paint() {
    for (const b of all("#layout [data-layout]"))
      b.classList.toggle("on", b.dataset.layout === layout);
    $("layout-now").textContent = layout[0].toUpperCase() + layout.slice(1);
    $("diff").hidden = compare.length < 2;
    mark($("diff"), diffOn);
    for (const c of all(".pk-card"))
      c.classList.toggle("picked", c.dataset.k === pick);
    for (const b of all(".pk-pick")) {
      const d = b.dataset,
        on = d.g ? pickedLook(d) : d.k === pick;
      mark(b, on);
      b.textContent = on ? "✓ Picked" : "Pick";
    }
    paintGallery();
    wear();
    paintMessages();
    for (const f of all(".pp-frame[data-n]")) {
      const d = f.dataset;
      f.classList.toggle("picked", d.k === pick && pickedLook(d));
    }
    $("now").textContent = gName(cur);
    $("open").hidden = !things().length;
    const { now, as } = spoken();
    $("language-sw").hidden = !(as("English") && as("Spanish"));
    for (const [id, says] of [
      ["look", (v) => v.toLowerCase() === look],
      ["language", (v) => as(v) === now],
    ])
      for (const b of all(`#${id} button`)) {
        const v = b.dataset.v,
          on = says(v);
        b.classList.toggle("on", on);
        if (on) $(`${id}-sw`).querySelector(".pp-now").textContent = v;
      }
    P.paintSizes();
    paintPane();
    const bar = $("pickbar");
    if (bar) {
      const icon = span(),
        l = barLook(),
        title = l ? join(String(l.n), l.title) : gName(cur),
        on = l
          ? pickedLook({ k: cur, g: String(l.group), n: String(l.n) })
          : pick === cur;
      if (on) icon.innerHTML = CHECK;
      bar.classList.toggle("picked", on);
      bar.replaceChildren(icon, on ? `${title} picked` : `Pick ${title}`);
    }
    sync();
  }
  /* Each {to, from, words}: the sessions it is for, the drawings
     it starts from, as 1/v3, and my words. They wait on this device beside
     live.js's drafts, which it prunes: so the key and the {v, at} are its. */
  let messages = [];
  const blocks = new WeakMap(),
    kept = () =>
      `draft:${$("watch")?.dataset.session || "page"}:${D.SUBJECT}:messages`;
  // Every session here, bar a closed one.
  const everyone = () => {
    const open = D.HERE.filter((n) => D.SESSIONS[n]?.colour !== "grey");
    return open.length ? open : [...D.HERE];
  };
  // Who drew the newest round and is open still; else the session holding it.
  function drawers() {
    const ks = Object.keys(D.VARIATIONS).filter((k) => gen(k) === gen(D.FIRST)),
      drew = unique(ks.map((k) => D.VARIATIONS[k].drew?.n)),
      open = everyone().filter((n) => drew.includes(n));
    return open.length ? open : [D.SESSION];
  }
  /* A new message goes straight to who draws. For several, it starts from
     no drawing until I click: each improves its own. */
  const blank = () => {
    const to = drawers();
    return { to, from: to.length > 1 ? [] : tickedKeys(), words: "" };
  };
  function recall() {
    try {
      messages = JSON.parse(JSON.parse(localStorage.getItem(kept())).v);
    } catch (_e) {}
    if (!messages.length) messages = [blank()];
    // live.js may have put the phone's box's own draft back already.
    if (touch() && !messages[0].words) messages[0].words = $("fb").value;
  }
  /* A phone's box and my first message hold the same words. The box says
     them as a keystroke would, so live.js keeps or drops its draft. */
  function mirror() {
    const t = $("fb"),
      words = messages[0].words;
    if (!touch() || t.value === words) return;
    t.value = words;
    t.dispatchEvent(new Event("input", { bubbles: true }));
  }
  function keep() {
    const v = JSON.stringify(messages);
    if (messages.length === 1 && !messages[0].words)
      localStorage.removeItem(kept());
    else localStorage.setItem(kept(), JSON.stringify({ v, at: Date.now() }));
  }
  function press(cls, text, title, act) {
    const b = el("button", cls, text);
    b.type = "button";
    b.title = title;
    b.onclick = () => {
      act();
      sent = false;
      keep();
      paintMessages();
      sync();
    };
    return b;
  }
  const opened = new WeakSet();
  function option(m, key, id, cls, label, title) {
    const on = m[key].includes(id);
    return press(on ? `${cls} on` : cls, label, title, () => {
      m[key] = on ? m[key].filter((x) => x !== id) : [...m[key], id].sort();
    });
  }
  const row = (cls, label, ...items) =>
    div(`line${cls}`, span("lab2", label), ...items);
  function lines(m, i) {
    const others = Object.keys(D.SESSIONS).filter((n) => !D.HERE.includes(n));
    const extra = others.filter((n) => m.to.includes(n));
    const to = row(" to", "To"),
      rows = [to],
      more = opened.has(m);
    if (D.HERE.length > 1) {
      const here = everyone(),
        on = here.every((n) => m.to.includes(n));
      const cls = on ? "sq plain on" : "sq plain";
      function selectAll() {
        const rest = m.to.filter((n) => others.includes(n));
        m.to = on ? rest : [...here, ...rest];
      }
      to.append(
        press(cls, "All", "Every session on this prototype", selectAll),
      );
    }
    function square(n) {
      const { name, word, colour, co } = D.SESSIONS[n];
      const b = option(m, "to", n, "sq", n, `${n} · ${name} · ${word}`);
      if (colour === "grey") b.classList.add("gone");
      b.style.setProperty("--c", `var(--${colour})`);
      b.append(circle(co));
      return b;
    }
    const numbers = [...D.HERE, ...extra].filter((n) => D.SESSIONS[n]);
    const expand = () => (more ? opened.delete(m) : opened.add(m));
    if (D.ALONE) {
      // Its one drawer, named: nothing to choose.
      for (const n of numbers) {
        const chip = span("chip g", "");
        chip.style.setProperty("--c", "var(--grey)");
        chip.append(circle(D.SESSIONS[n].co), n);
        to.append(chip, el("strong", "", D.SESSIONS[n].company));
      }
    } else
      to.append(
        ...numbers.map(square),
        press("sq plain add", more ? "−" : "+", "Another session", expand),
      );
    if (more) {
      const fresh = el("a", "word", "Launch new ↗");
      Object.assign(fresh, { href: "/p/launch/00", target: "_blank" });
      const rest = others.filter((n) => !m.to.includes(n));
      rows.push(row(" to", "Add", ...rest.map(square), fresh));
    }
    // A message can still name a drawing from another round.
    const shown = keys(),
      ids = unique([...shown, ...m.from]);
    if (ids.length > 1 || messages.length > 1) {
      const from = row("", "From");
      for (const k of ids) {
        const word = shown.includes(k) ? k.split("/")[1] : `g${k}`;
        const title = D.VARIATIONS[k].direction;
        from.append(option(m, "from", k, "word", word, title));
      }
      if (messages.length > 1) {
        const remove = () => messages.splice(i, 1);
        from.append(press("word away", "×", "Remove this message", remove));
      }
      rows.push(from);
      if (!m.from.length && m.to.length > 1)
        rows.push(el("p", "", "Each one improves its own drawing."));
    }
    return rows;
  }
  function under(m, i) {
    const notes = [];
    const tweaks = !i && studio().line() && $("st").textContent;
    if (tweaks) notes.push(`With ${tweaks}.`);
    for (const n of m.to) {
      const { word, colour } = D.SESSIONS[n];
      if (colour === "grey")
        notes.push(`${n} is closed: another AI takes your words.`);
      else if (word === "working")
        notes.push(`${n} draws next, once its turn ends.`);
    }
    return notes.map((text) => el("p", "", text));
  }
  /* Review's messages: each stands in one block for its whole life,
     so a redraw never takes my cursor. */
  function block(m) {
    const t = el("textarea"),
      pics = $("pbar").querySelector(".att").cloneNode(true);
    for (const x of all(".chipf", pics)) x.remove();
    delete pics.dataset.held;
    t.placeholder = D.ALONE ? `Feedback for ${D.SESSION}` : "Feedback";
    t.setAttribute("aria-label", t.placeholder);
    t.value = m.words;
    t.oninput = () => {
      m.words = t.value;
      sent = false;
      keep();
      mirror();
      sync();
    };
    const b = div("msg", div("lines"), t, pics, div("under"));
    blocks.set(m, b);
    return b;
  }
  function another() {
    const to = D.HERE.length > 1 ? [] : [...D.HERE];
    messages.push({ to, from: tickedKeys(), words: "" });
  }
  function paintMessages() {
    const home = $("pk-feedback");
    if (!home) return;
    const mine = messages.map((m, i) => {
      m.to = m.to.filter((n) => D.SESSIONS[n]);
      m.from = m.from.filter((k) => k in D.VARIATIONS);
      const b = blocks.get(m) || block(m);
      b.querySelector(".lines").replaceChildren(...lines(m, i));
      b.querySelector(".under").replaceChildren(...under(m, i));
      return b;
    });
    const moved = mine.some((b, i) => home.children[i] !== b);
    if (moved || home.childElementCount !== mine.length + 1) {
      const why = "For someone who should hear something else";
      const add = press("word more", "+ Another message", why, another);
      add.hidden = D.ALONE;
      home.replaceChildren(...mine, add);
      heldPictures.draw();
    }
    mirror();
  }
  // Review and Edit remember separate divider positions, measured at the grip's middle.
  const LOW = 25,
    HIGH = 75,
    cuts = {};
  let grabbed = 0;
  const gripOf = (e) => (e.target.matches?.(".pk-grip") ? e.target : null);
  const cutOf = (grip) => cuts[grip.parentNode.id] ?? 60;
  function cutAt(grip, percent) {
    const cut = Math.max(LOW, Math.min(HIGH, percent));
    cuts[grip.parentNode.id] = cut;
    grip.parentNode.style.setProperty("--cut", `${cut}%`);
    const said = Math.round(cut);
    grip.setAttribute("aria-valuemin", LOW);
    grip.setAttribute("aria-valuemax", HIGH);
    grip.setAttribute("aria-valuenow", said);
    grip.setAttribute("aria-valuetext", `${said}% above`);
  }
  listen("pointerdown", (e) => {
    if (!gripOf(e) || e.button !== 0 || !e.isPrimary) return;
    e.preventDefault();
    const { top, height } = e.target.getBoundingClientRect();
    grabbed = e.clientY - (top + height / 2);
    e.target.setPointerCapture(e.pointerId);
    e.target.classList.add("drag");
  });
  listen("pointermove", (e) => {
    if (!gripOf(e) || !e.target.hasPointerCapture(e.pointerId)) return;
    const { top, height } = e.target.parentNode.getBoundingClientRect();
    if (height) cutAt(e.target, (100 * (e.clientY - grabbed - top)) / height);
  });
  listen("lostpointercapture", (e) => {
    if (gripOf(e)) e.target.classList.remove("drag");
  });
  listen("keydown", (e) => {
    if (!gripOf(e)) return;
    const by = e.shiftKey ? 10 : 1,
      cut = cutOf(e.target),
      to = { ArrowUp: cut - by, ArrowDown: cut + by, Home: LOW, End: HIGH }[
        e.key
      ];
    if (to === undefined) return;
    e.preventDefault();
    cutAt(e.target, to);
  });

  // Only the first message carries studio's edits. A complete pick without words locks in.
  function posted() {
    const drafts = messages.map(({ to, from, words }) => ({
      to,
      from,
      words: words.trim(),
    }));
    const first = drafts[0],
      edits = studio().line();
    if (first && edits)
      first.words = [edits, first.words].filter(Boolean).join(". ");
    return drafts.some((m) => m.words) ? drafts : [];
  }
  /* Once sent, it reads Sent until anything changes. While it types, a
     redraw never opens it again. */
  function sync() {
    const b = $("send"),
      all = posted();
    b.classList.remove("gone");
    b.classList.toggle("busy", typing);
    b.classList.toggle("sent", sent);
    const ready = all.length ? all.every((m) => m.to.length && m.words) : pick,
      left = groups(pick).find((g) => !lk[`${pick}|${g}`]);
    b.disabled = typing || (!sent && (!ready || !!left));
    // A pick waits until each of its groups has a look.
    const to = D.ALONE ? ` to ${D.SESSION}` : "";
    b.textContent =
      left && !sent ? `Pick a look in ${left}` : (sent ? "Sent" : "Send") + to;
  }
  async function send() {
    const b = $("send"),
      t = $("fb"),
      all = posted();
    if (b.disabled || sent) return;
    typing = true;
    sync();
    // A press reaches 1100 with no query, so it names its session itself.
    const form = {
      act: "send",
      session: D.SESSION,
      subject: D.SUBJECT,
      view: cur,
      pick,
      looks: pick ? chosen() : "",
      messages: JSON.stringify(all),
    };
    const got = await live.post(form, location.pathname);
    typing = false;
    if (!got.ok) {
      sync();
      b.classList.add("gone");
      live.said(got.said);
      return;
    }
    // A message that missed a closed session stays, for that one alone.
    const { missed = [], said = "" } = got.said ? JSON.parse(got.said) : {};
    const left = messages.filter((m) => m.to.some((n) => missed.includes(n)));
    if (left[0] !== messages[0]) studio().clear();
    held = studio().line();
    for (const m of left) m.to = m.to.filter((n) => missed.includes(n));
    messages = left.length ? left : [blank()];
    keep();
    t.value = "";
    heldPictures.draw();
    live.sent(t);
    sent = !left.length;
    if (sent) tab = "review";
    fit();
    paint();
    if (said) live.said(said);
  }
  /* The phone's feedback bar opens while I type in it, or while it holds my words
     or a pointed part, and grows with the text. */
  function fit() {
    const t = $("fb"),
      b = $("pbar");
    const opened =
      document.activeElement === t || !!t.value.trim() || !!studio().line();
    b.classList.toggle("open", opened);
    t.style.height = "auto";
    // It grows with my words, up to a third of the window.
    t.style.height = `${opened ? Math.min(Math.max(t.scrollHeight + 4, 84), innerHeight / 3) : 40}px`;
  }

  function render() {
    draw();
    paint();
    fit();
  }
  function changed() {
    sent = false;
    render();
  }
  function viewAlone(k, n = "") {
    cur = k;
    inView = n;
    compare = [];
    if (covers()) open = false;
    startFrom();
  }
  // A variation opens on its first two looks side by side: one fix, Today then Proposed.
  function pairOf(k) {
    const two = optionsOf(k).slice(0, 2);
    cur = k;
    inView = two[0];
    compare = two.length > 1 ? two.map((n) => `${k}|${n}`) : [];
  }
  function viewPair(k) {
    pairOf(k);
    if (covers()) open = false;
    startFrom();
  }
  // A page's row opens it in each frame in view: the looks compared stay so.
  function viewPage(k, page) {
    ({ who, step } = page);
    if (k !== cur) viewPair(k);
    else {
      if (covers()) open = false;
      changed();
    }
    // Opened alone on my phone, the panel stands under the frame.
    $("stage").scrollIntoView({ block: "nearest" });
  }
  function showGallery(as) {
    galleryAs = as;
    if (as === "This variation") return viewPair(cur);
    changed();
  }
  function choose(k, g, n) {
    if (g) {
      const id = `${k}|${g}`;
      lk[id] = lk[id] === n ? "" : n;
      // Its last look let go, the variation is picked no more: no button would say it was.
      pick = groups(k).some((x) => lk[`${k}|${x}`]) ? k : "";
      if (lk[id] && !ticked().includes(`${k}|${n}`)) return viewAlone(k, n);
    } else {
      pick = pick === k ? "" : k;
      if (pick && !tickedKeys().includes(k)) return viewAlone(k);
    }
    changed();
  }
  // Exactly one or two options stay visible. Removing one leaves the other alone.
  function tick(k, n) {
    const id = `${k}|${n}`,
      now = ticked();
    if (now.length === 2) {
      if (!now.includes(id))
        return live.said("2 show at most: click one to take it off first.");
      return viewAlone(...now.find((x) => x !== id).split("|"));
    }
    if (now[0] !== id) compare = [...now, id];
    startFrom();
  }
  // Only a single message follows ticks. Multiple messages keep their own From.
  function startFrom() {
    if (messages.length === 1) {
      messages[0].from = tickedKeys();
      keep();
    }
    changed();
  }
  /* A new round: no pick, no looks, Send open again, the view on the
     newest generation's first variation. My unsent words, pointed parts
     and marks stay, each with its own variation. */
  function round() {
    pick = "";
    lk = {};
    sent = false;
    pairOf(D.FIRST);
    if (!messages.some((m) => m.words)) messages = [blank()];
  }
  /* The hash names a variation, as 2/v3, or pick: the app door's show_page sets it. */
  function hashed() {
    const k = decodeURIComponent(location.hash.slice(1));
    if (k in D.VARIATIONS) pairOf(k);
    else if (k === "pick" && pick) pairOf(pick);
    else return;
    if (covers()) open = false;
    // No click of mine: a message with no words yet starts as a new one does.
    if (messages.length === 1 && !messages[0].words)
      messages[0].from = blank().from;
    changed();
  }

  // The options in view, where they stand, each alone in the window: prototype-page.py's full_size().
  function fullSize() {
    const q = new URLSearchParams({
      subject: D.SUBJECT,
      session: D.SESSION,
      who,
      step,
      look,
    });
    for (const { k, n } of things()) q.append("show", `${k}|${n}`);
    window.open(`${D.BASE}full?${q}`, "_blank");
  }

  listen("click", (e) => {
    const t = e.target.closest(
      ".pk-pick, .pp-thumb, #gallery-as button, .pk-row, .pk-card, #pickbar, #look button, #language button, " +
        "#size [data-size], #layout [data-layout], #open, #diff, #pane-tog, #tabs [data-tab], #send, #back",
    );
    // Size allows several presses before its menu closes.
    for (const m of all("details.pp-size[open]")) {
      if (!m.contains(e.target) || (t && m.matches(".pp-pick,#layout")))
        m.open = false;
    }
    if (!t) return;
    if (t.id === "back") {
      location.href = D.BASE;
      return;
    }
    if (!$("proto")) return;
    const { k, g, n, v, size, layout: mode, tab: next } = t.dataset;
    if (t.id === "send") return send();
    if (t.id === "open") return fullSize();
    if (next || t.id === "pane-tog") {
      if (next) tab = next;
      else open = !open;
      return paintPane();
    }
    if (t.matches(".pk-pick")) return choose(k, g, n);
    if (t.matches(".pp-thumb")) return tick(k, n);
    if (t.matches(".pk-row[data-step]")) return viewPage(k, t.dataset);
    if (t.matches(".pk-row,.pk-card")) return viewPair(k);
    if (t.closest("#gallery-as")) return showGallery(v);
    if (t.id === "pickbar") {
      const l = barLook();
      return l ? choose(cur, String(l.group), String(l.n)) : choose(cur);
    }
    if (t.id === "diff") {
      diffOn = !diffOn;
      paint();
      return differences();
    }
    if (t.closest("#look")) look = v.toLowerCase();
    else if (t.closest("#language")) {
      const { now, as } = spoken(),
        to = as(v).screens;
      step = to[now.screens.indexOf(step)] ?? to[0];
    } else if (size) P.toggle(size);
    else if (mode) {
      layout = mode;
      localStorage.setItem("proto-layout", layout);
    } else return;
    changed();
  });
  // A menu opened near the right edge slides its list back inside.
  function slide({ target }) {
    if (!target.matches("details.pp-size[open]")) return;
    const list = target.querySelector(".pp-size-list");
    if (!list) return;
    list.style.left = "";
    const z = parseFloat(document.documentElement.style.zoom) || 1,
      past = list.getBoundingClientRect().right + 8 - innerWidth;
    if (past > 0) list.style.left = `${-past / z}px`;
  }
  listen("toggle", slide, true);
  listen("input", (e) => {
    if (e.target.id === "fb") {
      // Typed in the phone's box: my first message's block takes it too.
      const first = messages[0],
        box = first && blocks.get(first)?.querySelector("textarea");
      if (first && touch() && first.words !== e.target.value) {
        first.words = e.target.value;
        keep();
        if (box) box.value = first.words;
        heldPictures.draw();
      }
      sent = false;
      sync();
      fit();
    }
  });
  for (const type of ["focusin", "focusout"])
    listen(type, (e) => {
      if (e.target.id === "fb") fit();
    });
  addEventListener("ws-zoom", fitFrames);
  addEventListener("hashchange", hashed);
  // studio.js asks for a tab, as a part pinned opens Edit.
  addEventListener("proto-tab", (e) => {
    open = true;
    tab = e.detail;
    paintPane();
  });

  function read() {
    if (!P.read(D)) return false;
    for (const v of Object.values(D.VARIATIONS))
      v.looks = (v.looks || []).filter((l) => l && l.n != null && l.n !== "");
    if (!(cur in D.VARIATIONS)) cur = D.FIRST;
    settle();
    sized.observe($("fb"));
    sized.observe($("stage"));
    return true;
  }
  live.ready(() => {
    if (!read()) return;
    high = newest();
    pairOf(D.START || cur);
    open = !covers();
    recall();
    for (const grip of all(".pk-grip")) cutAt(grip, cutOf(grip));
    // Pointed parts and hand edits change the line: studio.js says so.
    addEventListener("proto-line", () => {
      if (studio().line() === held) return;
      held = studio().line();
      sent = false;
      paintMessages();
      sync();
      fit();
    });
    heldPictures.on(D.SESSION, () =>
      covers() ? $("fb") : $("pk-feedback")?.querySelector("textarea"),
    );
    heldPictures.draw();
    changed();
    hashed();
  });
  live.drawn(() => {
    if (!read()) return;
    if (newest() > high) {
      high = newest();
      round();
    }
    if (pick && !(pick in D.VARIATIONS)) pick = "";
    compare = compare.filter((t) => t.split("|")[0] in D.VARIATIONS);
    render();
  });
})();
