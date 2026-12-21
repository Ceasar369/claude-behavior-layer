/* walk-shots.js — the Screenshots tab's own script: it fills the frame 1100 draws, from the pictures' data beside it. */
(() => {
  const $ = (id) => document.getElementById(id);
  const TOUCH = matchMedia("(hover:none) and (pointer:coarse)");
  const small = () => TOUCH.matches;
  const SPOKEN = { en: "English", es: "Spanish" },
    SIZES = ["Mac", "Phone"];
  // One phone screen's shape: a phone picture, at any pixel scale, shows so one screen fills the frame's height.
  const PHONE_W = 390,
    PHONE_H = 844;
  const label = (s) => [s.n, s.title].filter(Boolean).join(" ") || "Picture";

  let D = { journeys: [], speeds: [1], base: 1500, pic: "", nn: "" };
  // Where I am: a journey and its step. What I picked stays from one step to the next.
  let at = { j: 0, i: 0 },
    show = "",
    speaks = "en",
    zoom = 100,
    layout = "Row",
    theme = "Light",
    state = "",
    speed = 0,
    aimed = "Mac";
  let tab = "steps",
    tray = true,
    gallery = true,
    timer = 0,
    standing = false,
    open = new Set();

  const J = () => D.journeys[at.j],
    S = () => J().steps[at.i];
  // A step's looks, each {language: {size: picture}}: "" is plain, "dark", "before", "dark-after" the others.
  const looks = (s) => ({ [s.look]: s.pics, ...s.alt });
  const has = (s, word) =>
    Object.keys(looks(s)).some((k) => k.split("-").includes(word));
  const seen = (word) => J().steps.some((s) => has(s, word));
  const themeOf = (k) => (k.split("-").includes("dark") ? "Dark" : "Light");
  const stateOf = (k) =>
    k.split("-").find((w) => w === "before" || w === "after") || "";
  // The look nearest to the theme and state I picked: the same theme counts most.
  function look(s = S()) {
    const want = [theme === "Dark" && "dark", state].filter(Boolean);
    const score = (k) =>
      (k.split("-").includes("dark") === want.includes("dark") ? 2 : 0) +
      (state && k.split("-").includes(state) ? 1 : 0);
    return Object.keys(looks(s)).reduce((a, k) =>
      score(k) > score(a) ? k : a,
    );
  }
  const pool = (s = S()) => looks(s)[look(s)];
  const lang = (s = S()) =>
    pool(s)[speaks] ? speaks : Object.keys(pool(s))[0];
  const all = (s = S()) =>
    SIZES.filter((z) => pool(s)[lang(s)][z]).map((z) => ({
      ...pool(s)[lang(s)][z],
      z,
    }));
  const mode = () => {
    const a = all();
    return a.length === 1 ? a[0].z : show;
  };
  const pics = () => all().filter((p) => mode() === "Both" || p.z === mode());
  const src = (p) => `${D.pic}/${p.id}`;

  // ---- my place, kept through a reload ----------------------------------------------

  const KEPT = `shots:${location.pathname}`;
  function keep() {
    try {
      sessionStorage.setItem(
        KEPT,
        JSON.stringify({
          file: all()[0].file,
          show,
          speaks,
          layout,
          theme,
          state,
          speed,
          tab,
          tray,
          gallery,
          open: [...open],
          playing: !!timer,
        }),
      );
    } catch (_e) {}
  }
  // Where the picture kept as FILE now stands, or null once it is gone.
  function find(file) {
    for (const [j, g] of D.journeys.entries())
      for (const [i, s] of g.steps.entries())
        for (const [v, pics] of Object.entries(looks(s)))
          for (const [l, by] of Object.entries(pics))
            for (const z of SIZES)
              if (by[z] && by[z].file === file) return { j, i, l, z, v };
    return null;
  }

  // ---- my notes, kept on this device until Send ---------------------------------------

  // A note is {file, who, what, text, sent}. They belong to the session, since a number is used again.
  const NOTES = () =>
    `shot-notes:${($("watch") || { dataset: {} }).dataset.session || D.nn}`;
  let notes = [];
  function readNotes() {
    try {
      notes = JSON.parse(localStorage.getItem(NOTES()) || "[]");
    } catch (_e) {
      notes = [];
    }
    // A note sent goes with its picture. One unsent stays, whatever happened to it.
    notes = notes.filter((n) => !n.sent || find(n.file));
  }
  function keepNotes() {
    try {
      localStorage.setItem(NOTES(), JSON.stringify(notes));
    } catch (_e) {}
  }
  const unsent = () => notes.filter((n) => n.text.trim() && !n.sent);
  function target() {
    const a = pics();
    return a.find((p) => p.z === aimed) || a[0];
  }
  const what = (p) =>
    [label(S()), p.z, SPOKEN[lang()], look().replace("-", " ")]
      .filter(Boolean)
      .join(" · ");

  function write(text) {
    const p = target(),
      old = notes.find((n) => n.file === p.file);
    if (old) Object.assign(old, { text, sent: false });
    else
      notes.push({
        file: p.file,
        who: `${J().who} · ${J().journey}`,
        what: what(p),
        text,
        sent: false,
      });
    keepNotes();
    paintSend();
    paintNoted();
  }

  // ---- the parts --------------------------------------------------------------------

  const el = (tag, cls = "", text = "") => {
    const e = document.createElement(tag);
    e.className = cls;
    e.textContent = text;
    return e;
  };
  function button(cls, data) {
    const b = el("button", cls);
    Object.assign(b.dataset, data);
    return b;
  }

  function paintRail() {
    const first = !at.j && !at.i,
      last = at.j === D.journeys.length - 1 && at.i === J().steps.length - 1;
    $("crumb").replaceChildren(
      el("h1", "", J().who),
      el("span", "", J().journey),
      el("span", "", `· ${label(S())}`),
      el("span", "place", `${at.i + 1} of ${J().steps.length}`),
    );
    $("back").disabled = first;
    $("next").disabled = last;
    $("play").disabled = last && !timer;
    $("play").textContent = timer ? "Pause" : "Play";
    $("speed").textContent = `${D.speeds[speed]}×`;
    const sizes = all().length,
      tongues = Object.keys(pool()).filter((l) => SPOKEN[l]);
    menu("show", mode(), (v) => sizes > 1 || v === mode());
    menu(
      "language",
      lang(),
      (v) => tongues.includes(v),
      (v) => (v || "").toUpperCase(),
    );
    $("language").hidden = tongues.length < 2;
    $("theme").hidden = !seen("dark");
    menu("theme", themeOf(look()));
    $("state").hidden = !(seen("before") || seen("after"));
    menu("state", stateOf(look()), seen, (v) =>
      v.replace(/^./, (c) => c.toUpperCase()),
    );
    menu("layout", layout);
    $("zoom-now").textContent = `${zoom}%`;
    $("zoom-at").value = zoom;
    for (const b of document.querySelectorAll("#zoom [data-zoom]"))
      b.classList.toggle("on", +b.dataset.zoom === zoom);
    for (const [id, on, name] of [
      ["pane-tog", tray, "Tray"],
      ["gallery-tog", gallery, "Gallery"],
    ]) {
      $(id).classList.toggle("on", on);
      $(id).setAttribute("aria-pressed", String(on));
      $(id).title = (on ? "Close " : "Open ") + name;
    }
  }
  function menu(id, on, offered = () => true, word = (v) => v) {
    $(`${id}-now`).textContent = word(on);
    for (const b of document.querySelectorAll(`#${id} [data-v]`)) {
      b.classList.toggle("on", b.dataset.v === on);
      b.hidden = !offered(b.dataset.v);
    }
  }
  function paintSend(sent = false) {
    const b = $("send");
    b.classList.remove("gone");
    b.classList.toggle("sent", sent);
    b.disabled = !unsent().length;
    b.textContent = sent ? `Sent to ${D.nn}` : "Send";
  }

  // A heading's fold, and the fold of the walk inside it: each stays as I left it, whatever picture I move to.
  const folds = (g) =>
    [[g.team, g.group], g.inside && [g.team, g.group, g.inside]]
      .filter(Boolean)
      .map((names) => names.join("\n"));
  function heading(fold, name, count) {
    const here = folds(J()).includes(fold),
      b = button(`pk-row journey${here ? " here" : ""}`, { fold });
    b.title = name;
    b.setAttribute("aria-expanded", String(open.has(fold)));
    b.append(el("span", "name", name), el("span", "count", `· ${count}`));
    return b;
  }
  function stepRow(s, j, i) {
    const on = j === at.j && i === at.i,
      r = button(`pk-row step${on ? " on" : ""}`, { j, i });
    r.title = label(s);
    if (on) r.setAttribute("aria-current", "step");
    if (s.n) r.append(el("span", "dim", s.n));
    r.append(el("span", "name", s.title || "Picture"));
    return r;
  }
  // Steps: each session, its groups, and what each open one holds.
  function paintSteps() {
    const list = $("steps"),
      rows = [];
    D.journeys.forEach((g, j) => {
      const [group, walk] = folds(g),
        before = D.journeys[j - 1];
      if (before?.team !== g.team) rows.push(el("h2", "", g.team));
      if (!before || folds(before)[0] !== group) {
        const held = D.journeys.filter((x) => folds(x)[0] === group);
        rows.push(
          heading(
            group,
            g.group,
            held.reduce((n, x) => n + x.steps.length, 0),
          ),
        );
      }
      if (!open.has(group)) return;
      const steps = () => g.steps.map((s, i) => stepRow(s, j, i));
      if (!walk) {
        rows.push(...steps());
        return;
      }
      const box = el("div", "walk");
      box.append(heading(walk, g.inside, g.steps.length));
      if (open.has(walk)) box.append(...steps());
      rows.push(box);
    });
    list.replaceChildren(...rows);
  }
  // The row of the picture in view, or the closed heading holding it.
  function reveal() {
    const list = $("steps"),
      row =
        list.querySelector(".on") || [...list.querySelectorAll(".here")].pop();
    row.scrollIntoView({ block: "nearest" });
  }
  function fold(name) {
    if (!open.delete(name)) open.add(name);
    paintRail();
    paintSteps();
    for (const b of $("steps").querySelectorAll("[data-fold]"))
      if (b.dataset.fold === name) b.focus({ preventScroll: true });
    keep();
  }

  // Notes: the box for the picture in view, made once so my cursor never leaves it, then each note written.
  function paintNotes() {
    const p = target(),
      sizes = pics(),
      note = notes.find((n) => n.file === p.file);
    let box = $("notes").querySelector(".msg.now");
    if (!box) {
      box = el("div", "msg now");
      box.append(el("p"), el("strong"), el("div", "line"), el("textarea"));
      box.lastChild.placeholder = "Write a note";
      box.lastChild.setAttribute("aria-label", "Note");
      $("notes").replaceChildren(box, el("div", "noted"));
    }
    box.children[0].textContent = `${J().who} · ${J().journey}`;
    box.children[1].textContent = what(p);
    box.children[2].hidden = sizes.length < 2;
    box.children[2].replaceChildren(
      ...sizes.map((s) => {
        const b = button(`word${s.z === p.z ? " on" : ""}`, { aim: s.z });
        b.textContent = s.z;
        b.setAttribute("aria-pressed", String(s.z === p.z));
        return b;
      }),
    );
    if (
      box.lastChild.dataset.file !== p.file ||
      document.activeElement !== box.lastChild
    )
      box.lastChild.value = note ? note.text : "";
    box.lastChild.dataset.file = p.file;
    paintNoted();
  }
  function paintNoted() {
    const list = $("notes").querySelector(".noted");
    if (!list) return;
    list.replaceChildren(
      ...notes
        .filter((n) => n.text.trim())
        .map((n) => {
          const b = button("msg recall", { recall: n.file });
          b.append(
            el("small", "", n.who),
            el("strong", "", n.what),
            el("span", "", n.text),
          );
          if (n.sent) b.append(el("small", "", `Sent to ${D.nn}`));
          return b;
        }),
    );
  }

  function paintInfo() {
    const l = S().label,
      said = el("span");
    if (!l.kind)
      return $("info").replaceChildren(el("strong", "", "Not recorded"));
    said.append(
      el("strong", "", l.kind),
      ` · ${[l.site, l.screen || S().title].filter(Boolean).join(" · ")}`,
    );
    $("info").replaceChildren(said, el("span", "dim", l.address || ""));
  }

  function paintGallery() {
    const row = $("gallery");
    row.hidden = !gallery;
    if (!gallery) return;
    // Drawn again only when a picture of it changed: a press on a step moves the mark alone.
    const shown = J().steps.map((s) => {
      const a = all(s);
      return a.find((p) => p.z === mode()) || a[0];
    });
    const drew = shown.map((p) => p.id).join();
    if (row.dataset.drew !== drew) {
      row.dataset.drew = drew;
      row.replaceChildren(
        ...J().steps.map((s, i) => {
          const b = button("pp-thumb", { j: at.j, i }),
            frame = el("span", "pp-fw"),
            img = new Image();
          img.loading = "lazy";
          img.alt = "";
          img.width = shown[i].w || 1;
          img.height = shown[i].h || 1;
          img.src = src(shown[i]);
          frame.append(img);
          b.title = label(s);
          b.append(frame, el("span", "pp-tcap", label(s)));
          return b;
        }),
      );
    }
    [...row.children].forEach((b, i) => {
      b.dataset.j = at.j;
      b.classList.toggle("view", i === at.i);
      if (i === at.i) b.setAttribute("aria-current", "step");
      else b.removeAttribute("aria-current");
    });
    row.children[at.i].scrollIntoView({ block: "nearest", inline: "nearest" });
  }

  // ---- the stage: each picture in its own 16:9 frame, scrolled inside it -----------------

  function paintStage() {
    const stage = $("view"),
      w = stage.clientWidth,
      h = stage.clientHeight;
    if (!w || !h) return;
    const shown = pics(),
      gap = small() ? 10 : 16,
      cap = small() ? 22 : 24;
    const W = w - gap * 2,
      H = h - gap * 2,
      column = layout === "Column",
      two = shown.length > 1;
    // Every picture shows in a 16:9 frame, the biggest that fits its share of the stage.
    const frameW = Math.max(
        1,
        Math.min(
          two && !column ? (W - gap) / 2 : W,
          (((two && column ? (H - gap) / 2 : H) - cap) * 16) / 9,
        ),
      ),
      frameH = (frameW * 9) / 16;
    const sheet = el("div", `sheet${column ? " column" : ""}`);
    sheet.style.setProperty("--gap", `${gap}px`);
    for (const p of shown) {
      const figure = el("figure"),
        frame = el("div", `frame ${p.z === "Phone" ? "phone" : "mac"}`),
        img = new Image(),
        said = el("figcaption");
      // A desktop picture fills the frame's width, scroll bar apart. A phone's width is scaled so one phone screen fills its height.
      const wide =
        p.z === "Phone"
          ? `${((PHONE_W * frameH) / PHONE_H) * (zoom / 100)}px`
          : `${zoom}%`;
      frame.style.width = `${frameW}px`;
      frame.style.height = `${frameH}px`;
      frame.tabIndex = 0;
      frame.setAttribute("aria-label", `${p.z} picture, scrolls`);
      img.alt = "";
      img.src = src(p);
      img.style.width = wide;
      frame.append(img);
      figure.style.width = `${frameW}px`;
      said.append(
        `${p.w} × ${p.h} · `,
        [SPOKEN[lang()], p.time].filter(Boolean).join(" · "),
      );
      figure.append(frame, said);
      sheet.append(figure);
    }
    stage.replaceChildren(sheet);
  }
  function refit() {
    zoom = 100;
    $("view").scrollTo(0, 0);
  }

  function paint() {
    $("rail").hidden = !tray;
    // On a phone the tray covers the page: nothing under it takes a press.
    document.querySelector("main").inert = small() && tray;
    $("steps").hidden = tab !== "steps";
    $("notes").hidden = tab !== "notes";
    for (const b of document.querySelectorAll("[data-tab]")) {
      b.classList.toggle("on", b.dataset.tab === tab);
      b.setAttribute("aria-pressed", String(b.dataset.tab === tab));
    }
    paintRail();
    if (tray) {
      if (tab === "steps") {
        paintSteps();
        reveal();
      } else paintNotes();
    }
    paintInfo();
    paintGallery();
    paintStage();
    keep();
  }

  // ---- moving -------------------------------------------------------------------------

  function go(j, i) {
    at = { j, i };
    refit();
    if (small()) tray = false;
    paint();
  }
  function next() {
    if (at.i + 1 < J().steps.length) go(at.j, at.i + 1);
    else if (at.j + 1 < D.journeys.length) go(at.j + 1, 0);
    else stop();
  }
  function back() {
    if (at.i) go(at.j, at.i - 1);
    else if (at.j) go(at.j - 1, D.journeys[at.j - 1].steps.length - 1);
  }
  function stop() {
    clearInterval(timer);
    timer = 0;
  }
  function play() {
    stop();
    timer = setInterval(() => {
      next();
      if ($("next").disabled) {
        stop();
        paint();
      }
    }, D.base / D.speeds[speed]);
  }

  async function send() {
    const b = $("send"),
      going = unsent().map((n) => ({ file: n.file, text: n.text }));
    if (b.disabled || !going.length) return;
    b.disabled = true;
    const got = await live.post({ act: "send", notes: JSON.stringify(going) });
    if (!got.ok) {
      paintSend();
      b.classList.add("gone");
      live.said(got.said);
      return;
    }
    // A note I changed while it was typed is not the one sent.
    for (const n of notes)
      if (going.some((g) => g.file === n.file && g.text === n.text))
        n.sent = true;
    keepNotes();
    paintSend(!unsent().length);
    paintNoted();
  }

  // ---- presses ------------------------------------------------------------------------

  document.addEventListener("click", (e) => {
    if (!$("shots")) return;
    for (const m of document.querySelectorAll(".screens details[open]"))
      if (!m.contains(e.target)) m.open = false;
    const t = e.target.closest("button");
    if (!t || t.disabled) return;
    const d = t.dataset;
    if (t.id === "send") {
      stop();
      paintRail();
      return void send();
    }
    if (t.id === "play") {
      if (timer) stop();
      else play();
      return paint();
    }
    if (t.id === "speed") {
      speed = (speed + 1) % D.speeds.length;
      if (timer) play();
      return paint();
    }
    if (d.zoom) {
      zoom = +d.zoom;
      return paint();
    }
    stop();
    if (t.id === "back") back();
    else if (t.id === "next") next();
    else if (t.id === "pane-tog") {
      tray = !tray;
      paint();
    } else if (t.id === "gallery-tog") {
      gallery = !gallery;
      if (small()) tray = false;
      paint();
    } else if (d.tab) {
      tab = d.tab;
      paint();
    } else if (d.fold) fold(d.fold);
    else if (d.j) go(+d.j, +d.i);
    else if (d.aim) {
      aimed = d.aim;
      paintNotes();
    } else if (d.recall) {
      const to = find(d.recall);
      if (!to) return live.said("That picture is gone.");
      if (to.l) speaks = to.l;
      theme = themeOf(to.v);
      state = stateOf(to.v);
      show = aimed = to.z;
      go(to.j, to.i);
    } else if (d.v) {
      const menu = t.closest("details");
      menu.open = false;
      if (menu.id === "show") {
        show = d.v;
        if (d.v !== "Both") aimed = d.v;
      } else if (menu.id === "language") speaks = d.v;
      else if (menu.id === "theme") theme = d.v;
      else if (menu.id === "state") state = d.v;
      else layout = d.v;
      refit();
      paint();
    }
  });

  // A menu opens inside the window, whatever its button's place.
  document.addEventListener(
    "toggle",
    (e) => {
      if (!e.target.matches?.(".screens details") || !e.target.open) return;
      const list = e.target.lastElementChild;
      list.style.left = "";
      const over =
        list.getBoundingClientRect().right +
        8 -
        document.documentElement.clientWidth;
      if (over > 0) list.style.left = `${-over}px`;
    },
    true,
  );

  document.addEventListener("input", (e) => {
    if (e.target.id === "zoom-at") {
      const n = +e.target.value,
        near = Math.round(n / 25) * 25;
      zoom = Math.abs(n - near) <= 3 ? near : n;
      paintRail();
      paintStage();
    } else if (e.target.matches(".msg.now textarea")) write(e.target.value);
  });

  document.addEventListener("keydown", (e) => {
    if (!$("shots")) return;
    if (e.key === "Escape")
      for (const m of document.querySelectorAll(".screens details[open]"))
        m.open = false;
    if (e.target.closest?.("button, textarea, input, summary")) return;
    if (e.key === "ArrowRight") {
      stop();
      next();
    }
    if (e.key === "ArrowLeft") {
      stop();
      back();
    }
    if (e.key === " " && !$("play").disabled) {
      e.preventDefault();
      $("play").click();
    }
  });

  // ---- the page stands ------------------------------------------------------------------

  // The room the stage has moves with the tray, the gallery and the window.
  // Drawn on the next frame: drawn at once, it could move the very room it measures.
  const room = new ResizeObserver(() =>
    requestAnimationFrame(() => {
      if ($("shots") && standing) {
        paintStage();
      }
    }),
  );
  function read() {
    try {
      D = JSON.parse($("shots").textContent);
    } catch (_e) {
      return;
    }
    room.disconnect();
    room.observe($("view"));
    readNotes();
  }
  // A hash names screenshot K, counted from 1 in the order they show. It is taken once, then dropped,
  // so a reload keeps my own place.
  function hashed() {
    let k = parseInt(location.hash.slice(1), 10);
    if (!(k > 0)) return;
    history.replaceState(null, "", location.pathname + location.search);
    for (const [j, g] of D.journeys.entries())
      for (const [i, s] of g.steps.entries())
        for (const [v, pics] of Object.entries(looks(s)))
          for (const [l, by] of Object.entries(pics))
            for (const z of SIZES)
              if (by[z] && !--k) {
                if (l) speaks = l;
                if (Object.keys(by).length > 1) show = z;
                theme = themeOf(v);
                state = stateOf(v);
                for (const f of folds(g)) open.add(f);
                stop();
                return go(j, i);
              }
  }
  addEventListener("hashchange", () => {
    if ($("shots")) hashed();
  });
  function opened() {
    show = small() ? "Phone" : "Both";
    tray = !small();
    gallery = !small();
  }
  TOUCH.addEventListener("change", () => {
    if ($("shots")) {
      opened();
      refit();
      paint();
    }
  });

  function stand() {
    standing = true;
    opened();
    let was = null;
    try {
      was = JSON.parse(sessionStorage.getItem(KEPT) || "null");
    } catch (_e) {}
    if (was) {
      ({
        show = show,
        speaks = speaks,
        layout = layout,
        theme = theme,
        state = state,
        tab = tab,
        tray = tray,
        gallery = gallery,
      } = was);
      speed = D.speeds[was.speed] ? was.speed : 0;
      const to = find(was.file);
      if (to) at = { j: to.j, i: to.i };
      if (was.playing) play();
    }
    // Opened the first time, only what holds the picture in view stands open.
    open = new Set(was?.open || folds(J()));
    paintSend();
    paint();
    hashed();
  }
  live.ready(() => {
    if ($("shots")) {
      read();
      stand();
    }
  });
  // 1100 drew the pictures again: the one I was on stays mine, wherever it now sits.
  live.drawn(() => {
    if (!$("shots")) return stop();
    const was = standing && D.journeys.length ? all()[0].file : "";
    read();
    if (!standing) return stand();
    const to = find(was);
    at = to
      ? { j: to.j, i: to.i }
      : { j: Math.min(at.j, D.journeys.length - 1), i: 0 };
    paintSend($("send").classList.contains("sent") && !unsent().length);
    paint();
  });
})();
