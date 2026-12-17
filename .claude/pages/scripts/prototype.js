/* prototype.js — the subject's page: show, compare and pick variations and looks, and send my messages. */
/* Live redraws keep this device's drafts, picks and view. A newer round resets
   picks, leaving drafts and hand edits on their drawings. Since this script
   draws the frames it owns sizing. Studio owns the marks inside them. */
(() => {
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
  let cur = "",
    pick = "",
    inView = "",
    compare = [],
    lk = {};
  let who = "",
    step = "",
    data = "",
    look = "light",
    whole = false;
  let tab = "review",
    open = true,
    galleryOn = true,
    diffOn = false;
  let sent = false,
    typing = false,
    held = "",
    shown = "",
    galleryKey = "";
  let high = 0,
    trail = {},
    said = { state: "now" };
  // Only a newer round resets picks. A truncated file can reappear.
  const newest = () => parseInt(D.FIRST, 10) || 0;
  const gen = (k) => k.split("/")[0];
  const walked = () => D.WALKS[gen(cur)];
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
    const was = { who, step, data },
      now = P.standing(walked().walk, was);
    if (now === was) return;
    ({ who, step, data } = now);
    trail = {};
    said = { state: "now" };
  }
  function address(r, show, fill = data) {
    const q = new URLSearchParams({ who });
    if (step) q.set("step", step);
    if (fill) q.set("data", fill);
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
    f.title = join(label, l ? `look ${n}` : "", who, step, data);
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
    const chart = whole && [walked(), trail];
    const view = [who, step, data, layout, chart];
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
      stage.replaceChildren(
        ...(whole ? [flowChart()] : strip(options, P.picked())),
      );
      if (whole) drawChart();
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
  // Only the user's own press advances a filled page.
  function pressed(e) {
    if (said.state !== "filled" || !e.target.closest?.("button, a")) return;
    said.state = "pressed";
    paintSteps();
  }
  function loaded({ target: f }) {
    if (!f.matches?.("#stage iframe[data-at]")) return;
    f.dataset.loaded = "1";
    soon();
    fillGallery();
    f.contentDocument?.addEventListener("click", pressed, true);
  }
  listen("load", loaded, true);

  // A fill goes in by message. The page reports where its button led.
  const HAPPY = "Happy path";
  // Preserve a page's own navigation or fill without reloading it.
  function standing(frames) {
    for (const { dataset: d } of frames) d.at = frameAddress(d);
    shown = stageKey(things());
    changed();
  }
  function fillEnd(end) {
    said = { state: "filled", end };
    data = end.fill;
    const frames = stageFrames();
    const message = { proto: "fill", situation: data };
    for (const f of frames)
      f.contentWindow.postMessage(message, location.origin);
    standing(frames);
  }
  const stepsOf = () => walked().walk[who];
  function locate(steps, s) {
    for (const [i, x] of steps.entries()) {
      const w = x.ways.findIndex((way) => way.screens.includes(s));
      if (w >= 0) return [i, w];
    }
  }
  const place = () => locate(stepsOf(), step) || [0, 0];
  addEventListener("message", (e) => {
    if (e.origin !== location.origin || e.data?.proto !== "at") return;
    const f = stageFrames().find((one) => one.contentWindow === e.source);
    if (!f) return;
    const { walk } = walked(),
      s = String(e.data.step);
    const people = [e.data.who, who, ...Object.keys(walk)];
    const next = people.find((name) => walk[name] && locate(walk[name], s));
    if (!next || (s === step && next === who)) return;
    const [i, w] = place(),
      [j, v] = locate(walk[next], s);
    if (next !== who) trail = {};
    else if (i !== j || w !== v) trail[i] = stepsOf()[i].ways[w].name;
    who = next;
    step = s;
    data = "";
    said = { state: "moved", end: said.end };
    standing([f]);
  });
  function goTo(i, w = 0, person = who) {
    const way = walked().walk[person][i]?.ways[w];
    if (!way) return;
    for (const key of Object.keys(trail)) if (+key >= i) delete trail[key];
    said = { state: "now" };
    who = person;
    step = way.screens[0];
    data = "";
    whole = false;
    // Selecting the current step again empties it too.
    for (const f of stageFrames()) delete f.dataset.at;
    changed();
  }
  const whereOf = (s, w) =>
    s.ways.length > 1 ? `${s.name} · ${w.name}` : s.name;
  // An end with no group is a state to look at, as a data set: nothing follows it.
  const isState = (e) => e.drawn && !e.group;
  // States stand alone. Otherwise offer the happy path unless already drawn here.
  const happy = {
    group: "well",
    name: HAPPY,
    fill: HAPPY,
    drawn: true,
    whole: true,
  };
  const enabled = (e) => e.drawn && (!e.screen || e.screen === step);
  function endsHere() {
    const [i, w] = place(),
      { ends, press } = stepsOf()[i].ways[w];
    const hasHappy = ends.some((e) => enabled(e) && e.fill === HAPPY);
    if (ends.every(isState) || hasHappy) return ends;
    return [{ ...happy, press }, ...ends];
  }
  const nextStep = (steps, i) => steps.find((s, n) => n > i && !s.asked);
  function thenOf(e) {
    const next = nextStep(stepsOf(), place()[0]);
    if (e.fill === HAPPY && !e.whole && !e.stays && !e.to && next)
      return `${next.name} opens`;
    return e.then || (e.to ? `${e.to.split("/")[0]} opens` : "");
  }
  function choices(id, labels, selected, now = labels[selected]) {
    const rows = labels.map((name, i) => {
      const b = el("button", i === selected ? "on" : "", span("tick"), name);
      b.dataset.v = id === "who" ? name : i;
      return b;
    });
    $(id).replaceChildren(...rows);
    $(`${id}-sw`).querySelector(".pp-now").textContent = now;
  }
  function paintSteps() {
    const steps = stepsOf(),
      [i, w] = place(),
      at = steps[i],
      people = Object.keys(walked().walk);
    choices("who", people, people.indexOf(who));
    const names = steps.map(
      (s, j) => `${j + 1} · ${s.name}${s.asked ? ", when asked" : ""}`,
    );
    choices("where", names, i, `${i + 1} of ${steps.length} · ${at.name}`);
    const ways = at.ways.map((x) => x.name);
    choices("how", ways, w);
    $("how-sw").hidden = at.ways.length < 2;
    $("fl-back").disabled = i === 0;
    $("fl-next").disabled = i === steps.length - 1;
    const ends = endsHere(),
      states = ends.every(isState);
    // A screen of states starts on the first. Moving clears the highlight.
    const { end, state } = said;
    const on =
      state === "now" && states ? ends[0] : state === "moved" ? null : end;
    const list = $("fl-ends");
    list.replaceChildren();
    const labels = { ...D.GROUPS, state: "States", "": "Not drawn" };
    for (const [key, label] of Object.entries(labels)) {
      const box = div(`fl-group ${key}`, span("fl-head", label));
      for (const [j, e] of ends.entries()) {
        if ((isState(e) ? "state" : e.group) !== key) continue;
        const cls = e.name === on?.name ? "fl-end on" : "fl-end";
        const b = el("button", cls, e.name);
        b.dataset.end = j;
        b.disabled = !enabled(e);
        b.title = b.disabled ? `On the ${e.screen} screen` : thenOf(e);
        if (!e.drawn) b.title = "Not drawn yet";
        box.append(b);
      }
      if (box.childElementCount > 1) list.append(box);
    }
    $("fl-fill").hidden = whole || !ends.length;
    $("fl-then").hidden = whole || states;
    $("fl-all").textContent = whole
      ? "← Back to the page"
      : `See all ${D.STEPS_TAB.toLowerCase()}`;
    const line = $("fl-said");
    line.className = end?.group || "";
    if (state === "moved") {
      const where = whereOf(at, at.ways[w]);
      return line.replaceChildren(el("b", "", `Now on ${where}.`));
    }
    if (!end || state === "now")
      return line.replaceChildren(span("dim", "Nothing filled yet."));
    const then = thenOf(end);
    if (state === "pressed")
      return line.replaceChildren(then ? `${then}.` : "Pressed.");
    const { press } = end;
    let hint = press ? `Now press “${press}”.` : "Now press the page's button.";
    if (press === "" || isState(end)) hint = "Nothing to press.";
    line.replaceChildren(el("b", "", hint));
    if (then) line.append(span("dim", `Then: ${then}.`));
  }

  const PAINT = {
    session: "fill:#1e2b40,stroke:#60a5fa,stroke-width:3px,color:#e6e8ee",
    assumed:
      "fill:#2a2414,stroke:#fbbf24,stroke-width:2px,stroke-dasharray:5 3,color:#e6e8ee",
    done: "fill:#1b3326,stroke:#4ade80,stroke-width:2px,color:#e6e8ee",
    today: "fill:#1a1d26,stroke:#4b5162,stroke-width:1px,color:#8b91a3",
    none: "fill:#14161c,stroke:#4b5162,stroke-width:1px,stroke-dasharray:5 3,color:#6b7180",
    you: "fill:#3b2226,stroke:#f87171,stroke-width:2px,color:#e6e8ee",
  };
  const KEY = [
    "%% session: Where they stand",
    "%% assumed: Changed this round",
    "%% done: Walked",
    "%% today: Drawn",
    "%% none: Not drawn on purpose; may already work",
    "%% you: To judge",
  ];
  function flowChart() {
    const mine = stepsOf(),
      [i, w] = place(),
      people = Object.values(walked().walk),
      { judge, changed: gold } = walked(),
      steps = [];
    const index = (list, name) => list.findIndex((x) => x.name === name);
    // People share a box per step. Insert a new step after that person's previous step.
    for (const own of people) {
      let at = -1;
      for (const s of own) {
        let k = index(steps, s.name);
        if (k < 0) {
          k = at < 0 ? steps.length : at + 1;
          steps.splice(k, 0, { ...s, ways: [...s.ways] });
        } else
          for (const way of s.ways)
            if (index(steps[k].ways, way.name) < 0) steps[k].ways.push(way);
        at = k;
      }
    }
    const cites = steps.some((s) => s.ways.some((x) => x.flows.length)),
      id = (a, b) => `S${a}W${b}`,
      clean = (words) => words.replace(/["`]/g, "'"),
      lines = ["flowchart TB", ...KEY],
      styles = [],
      // Each class colours its box by a style line too: a class alone left markdown boxes grey.
      box = (key, words, cls) => {
        lines.push(`  ${key}["\`${words.map(clean).join("\n")}\`"]:::${cls}`);
        styles.push(`  style ${key} ${PAINT[cls]}`);
      };
    judge.forEach((u, k) => {
      const a = index(steps, u.step);
      box(`J${k}`, [`To judge${u.id ? ` · ${u.id}` : ""}`, u.text], "you");
      if (a >= 0) lines.push(`  J${k} -.- ${id(a, 0)}`);
    });
    const arrows = new Set();
    for (const [a, s] of steps.entries()) {
      const own = index(mine, s.name);
      for (const [b, way] of s.ways.entries()) {
        const here =
          mine[i].name === s.name && mine[i].ways[w].name === way.name;
        const key = id(a, b),
          words = [`${a + 1} · ${whereOf(s, way)}${here ? " · here" : ""}`];
        const { flows, ends } = way;
        if (flows.length)
          words.push(`Flow${flows.length > 1 ? "s" : ""} ${flows.join(", ")}`);
        else if (cites) words.push("No flow cited");
        const missing = [];
        for (const e of ends) {
          if (!e.drawn) missing.push(e.name);
          else if (e.stays)
            words.push([D.GROUPS[e.group], e.name].filter(Boolean).join(": "));
        }
        let cls = trail[own] === way.name ? "done" : "today";
        if (gold.includes(s.name)) cls = "assumed";
        box(key, words, here ? "session" : cls);
        if (missing.length) {
          const title = `Not drawn on purpose · ${missing.length}`;
          box(`${key}N`, [title, ...missing], "none");
          lines.push(`  ${key} -.- ${key}N`);
        }
      }
    }
    // Default arrows follow this person's next step. Explicit destinations can hand off.
    for (const own of people)
      for (const [k, s] of own.entries()) {
        const a = index(steps, s.name),
          after = index(steps, nextStep(own, k)?.name);
        for (const way of s.ways) {
          const from = id(a, index(steps[a].ways, way.name)),
            leads = new Map();
          for (const e of way.ends) {
            if (!e.drawn || e.stays) continue;
            const [to, by] = e.to.split("/"),
              n = to ? index(steps, to) : after;
            if (n < 0) continue;
            const dest = id(n, by ? Math.max(0, index(steps[n].ways, by)) : 0);
            if (!leads.has(dest)) leads.set(dest, []);
            leads.get(dest).push(e.name);
          }
          // With no flow or named outcome the page's button leads on.
          const implied = way.press !== "" && way.ends.every(isState);
          if (!cites && after >= 0 && implied)
            arrows.add(`  ${from} --> ${id(after, 0)}`);
          for (const [dest, names] of leads) {
            const label = clean(names.join("<br/>"));
            arrows.add(`  ${from} -- "${label}" --> ${dest}`);
          }
        }
      }
    lines.push(...arrows);
    const pre = el("pre", "wait", [...lines, ...styles].join("\n"));
    const frame = div("fl-chart fill", pre);
    frame.id = "items";
    return frame;
  }
  /* The chart opens in the direction that draws it biggest in the stage,
     both ways, top to bottom on a near tie. Its strip still flips it. It
     waits as pre.wait, out of the charts' sight, until its direction is
     known. CHROME is the strip's and the legend's height, about. */
  const CHROME = 90;
  async function direct() {
    const pre = $("stage").querySelector(".fl-chart pre.wait"),
      room = pre?.parentElement.clientWidth,
      high = (pre?.parentElement.clientHeight || 0) - CHROME;
    if (!room) return;
    const src = pre.textContent,
      size = (svg) => {
        const m = svg.match(/viewBox="[-\d.]+ [-\d.]+ ([\d.]+) ([\d.]+)"/);
        return m ? Math.min(1, room / +m[1], high > 0 ? high / +m[2] : 1) : 0;
      };
    try {
      const tb = size(await svgOf(src, "TB")),
        lr = size(await svgOf(src, "LR"));
      DIR[src] ||= lr > tb * 1.05 ? "LR" : "TB";
    } catch {}
    pre.className = "mmd";
  }
  let chartsAsked = null;
  // A dropped script or Mermaid response must not strand the chart.
  function loadCharts() {
    return new Promise((done, fail) => {
      const s = el("script");
      s.src = D.CHARTS;
      s.onload = done;
      s.onerror = () => {
        s.remove();
        chartsAsked = null;
        fail();
      };
      document.head.append(s);
    });
  }
  async function drawChart(tries = 0) {
    try {
      chartsAsked ||= loadCharts();
      await chartsAsked;
      await direct();
      await charts();
      if (!$("stage").querySelector(".fl-chart pre.pre")) return;
    } catch {}
    if (tries < 3)
      setTimeout(() => {
        if (!whole) return;
        $("stage").replaceChildren(flowChart());
        drawChart(tries + 1);
      }, 2000);
  }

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
      // Stacked phone frames fit the width, never enlarging phone sizes.
      const room = stage.clientWidth - PADDING;
      for (const box of all(".pp-fw", stage)) {
        const s = P.sizeOf(box.dataset.size),
          scale = room / s.w;
        P.size(
          box,
          s.key,
          Math.max(0.05, s.phone ? Math.min(1, scale) : scale),
        );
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
  const THUMB = 72;
  function thumb(k, n, size) {
    const { w, h } = P.sizeOf(size),
      v = D.VARIATIONS[k],
      l = findLook(k, n);
    const pic = el("img"),
      box = div("pp-fw waits", pic);
    box.style.width = `${(w * THUMB) / h}px`;
    box.style.height = `${THUMB}px`;
    pic.alt = "";
    // Fills don't need their own still. File stamps invalidate stale ones.
    const of = address(v.route, n, "");
    const q = new URLSearchParams({ of, size, at: D.STAMPS[k] });
    pic.dataset.still = `${D.BASE}still?${q}`;
    pic.onload = () => box.classList.remove("waits");
    const name = l ? join(l.group, n, l.title) : v.direction;
    const cap = span("pp-tcap", join(k.split("/")[1], name));
    const t = div("pp-thumb", box, span("pp-tick"), cap);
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
    panel("gallery", galleryOn, "gallery");
    if (!galleryOn) return;
    const ks = keys().filter((k) => D.VARIATIONS[k].route),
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
    const title = gName(cur),
      link = $("open"),
      route = D.VARIATIONS[cur]?.route;
    $("now").textContent = title;
    link.hidden = !route;
    if (route) link.href = address(route, shownOf());
    for (const b of all("#look button")) {
      const v = b.dataset.v,
        on = v.toLowerCase() === look;
      b.classList.toggle("on", on);
      if (on) $("look-sw").querySelector(".pp-now").textContent = v;
    }
    P.paintSizes();
    P.paintZoom();
    paintSteps();
    paintPane();
    const bar = $("pickbar");
    if (bar) {
      const icon = span(),
        on = pick === cur;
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
  // A new message is for every session here, bar a closed one.
  const everyone = () => {
    const open = D.HERE.filter((n) => D.SESSIONS[n]?.colour !== "grey");
    return open.length ? open : [...D.HERE];
  };
  /* A phone's box names nobody, so there a new message is the holder's alone.
     With several sessions here it starts from no drawing until I click: each
     improves its own. */
  const blank = () => ({
    to: touch() ? [D.SESSION] : everyone(),
    from: D.HERE.length > 1 ? [] : tickedKeys(),
    words: "",
  });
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
    to.append(...numbers.map(square));
    const expand = () => (more ? opened.delete(m) : opened.add(m));
    to.append(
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
    t.placeholder = "Feedback";
    t.setAttribute("aria-label", "Feedback");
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
    dragging = e.target.id === "zoom-at";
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
    const ready = all.length ? all.every((m) => m.to.length && m.words) : pick;
    b.disabled = typing || (!sent && !ready);
    b.textContent = sent ? "Sent" : "Send";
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
    if (touch()) open = false;
    startFrom();
  }
  function choose(k, g, n) {
    if (g) {
      const id = `${k}|${g}`;
      lk[id] = lk[id] === n ? "" : n;
      if (lk[id]) {
        pick = k;
        if (!ticked().includes(`${k}|${n}`)) return viewAlone(k, n);
      }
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
    cur = D.FIRST;
    inView = "";
    compare = [];
    if (!messages.some((m) => m.words)) messages = [blank()];
  }
  /* The hash names a variation, as 2/v3, or pick: the app door's show_page sets it. */
  function hashed() {
    const k = decodeURIComponent(location.hash.slice(1));
    if (k in D.VARIATIONS) cur = k;
    else if (k === "pick" && pick) cur = pick;
    else return;
    inView = "";
    if (touch()) open = false;
    // No click of mine: a message with no words yet starts as a new one does.
    if (messages.length === 1 && !messages[0].words)
      messages[0].from = blank().from;
    changed();
  }

  /* Open, while two compare: one tab each, the left one first. Chrome lets
     one press open one tab, so a tab it holds back, 1100 opens itself. */
  async function openBoth() {
    const [left, right] = compare.map((t) => {
      const [k, n] = t.split("|");
      return address(D.VARIATIONS[k].route, n);
    });
    window.open(left, "_blank");
    if (window.open(right, "_blank")) return;
    const got = await live.post({ act: "open", at: right }, location.pathname);
    if (!got.ok) live.said(got.said);
  }

  listen("click", (e) => {
    if (compare.length > 1 && e.target.closest("#open")) {
      e.preventDefault();
      openBoth();
    }
    const t = e.target.closest(
      ".pk-pick, .pp-thumb, #gallery-tog, .pk-row, .pk-card, #pickbar, #look button, " +
        "#who button, #where button, #how button, #fl-back, #fl-next, .fl-end, #fl-all, .fl-chart g.node, " +
        "#size [data-size], #zoom [data-zoom], #layout [data-layout], #diff, #pane-tog, #tabs [data-tab], #send, #back",
    );
    // Size and Zoom allow several presses before their menu closes.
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
    const { k, g, n, v, size, zoom, layout: mode, tab: next } = t.dataset;
    if (t.id === "send") return send();
    if (next || t.id === "pane-tog") {
      if (next) tab = next;
      else open = !open;
      return paintPane();
    }
    if (t.matches(".pk-pick")) return choose(k, g, n);
    if (t.matches(".pp-thumb")) return tick(k, n);
    if (t.matches(".pk-row,.pk-card")) return viewAlone(k, n);
    if (t.id === "gallery-tog") {
      galleryOn = !galleryOn;
      return paintGallery();
    }
    if (t.id === "pickbar") return choose(cur);
    if (t.closest("#who")) return goTo(0, 0, v);
    if (t.closest("#where")) return goTo(+v);
    if (t.closest("#how")) return goTo(place()[0], +v);
    if (t.id === "fl-back") return goTo(place()[0] - 1);
    if (t.id === "fl-next") return goTo(place()[0] + 1);
    if (t.matches(".fl-end")) return fillEnd(endsHere()[+t.dataset.end]);
    if (t.matches(".fl-chart g.node")) {
      const at = /S(\d+)W(\d+)/.exec(t.id);
      if (at) goTo(+at[1], +at[2]);
      return;
    }
    if (t.id === "diff") {
      diffOn = !diffOn;
      paint();
      return differences();
    }
    if (t.id === "fl-all") {
      whole = !whole;
      // A phone's panel covers the stage.
      if (touch()) open = false;
    } else if (t.closest("#look")) look = v.toLowerCase();
    else if (size) P.toggle(size);
    else if (zoom) return zoomTo(+zoom);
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
  /* The zoom inside the frames. The slider's drag snaps near a checkpoint;
     its arrow keys and a scroll over the menu reach every value. The
     frames stay loaded; studio.js draws its marks again. */
  let dragging = false,
    turned = 0;
  function zoomTo(percent, near) {
    P.zoomTo(percent, near);
    fitFrames();
    dispatchEvent(new Event("proto-zoomed"));
  }
  listen("pointerup", () => {
    dragging = false;
  });
  function wheel(e) {
    if (e.ctrlKey || !e.target.closest("#zoom")) return;
    e.preventDefault();
    turned -= e.deltaY / 5;
    const by = Math.trunc(turned);
    turned -= by;
    if (by) zoomTo(Math.round(P.zoom() * 100) + by);
  }
  listen("wheel", wheel, { passive: false });
  listen("input", (e) => {
    if (e.target.id === "zoom-at") zoomTo(Number(e.target.value), dragging);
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
    if (D.START) cur = D.START;
    open = !touch();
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
      touch() ? $("fb") : $("pk-feedback")?.querySelector("textarea"),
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
