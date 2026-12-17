/* walk-shots.js — the Screenshots tab's own script: it fills the frame 1100 draws, from the pictures' data beside it. */
(() => {
  const $ = (id) => document.getElementById(id);
  const TOUCH = matchMedia("(hover:none) and (pointer:coarse)");
  const small = () => TOUCH.matches;
  const SPOKEN = { en: "English", fr: "French" },
    SIZES = ["Mac", "Phone"];
  const clamp = (x, low, high) => Math.max(low, Math.min(high, x));
  const label = (s) => [s.n, s.title].filter(Boolean).join(" ") || "Picture";

  let D = { journeys: [], speeds: [1], base: 1500, pic: "", nn: "" };
  // Where I am: a journey and its step. What I picked stays from one step to the next.
  let at = { j: 0, i: 0 },
    show = "",
    speaks = "en",
    zoom = 100,
    layout = "Row",
    speed = 0,
    aimed = "Mac";
  let tab = "steps",
    tray = true,
    gallery = true,
    timer = 0,
    standing = false;
  // One picture's look: the size pressed to fill the width, the height its grip was dragged to, its place once zoomed.
  let full = "",
    dragged = 0,
    moved = {};

  const J = () => D.journeys[at.j],
    S = () => J().steps[at.i];
  const lang = (s = S()) => (s.pics[speaks] ? speaks : Object.keys(s.pics)[0]);
  const all = (s = S()) =>
    SIZES.filter((z) => s.pics[lang(s)][z]).map((z) => ({
      ...s.pics[lang(s)][z],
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
          speed,
          tab,
          tray,
          gallery,
          playing: !!timer,
        }),
      );
    } catch (_e) {}
  }
  // Where the picture kept as FILE now stands, or null once it is gone.
  function find(file) {
    for (const [j, g] of D.journeys.entries())
      for (const [i, s] of g.steps.entries()) {
        for (const [l, by] of Object.entries(s.pics))
          for (const z of SIZES)
            if (by[z] && by[z].file === file) return { j, i, l, z };
      }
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
    [label(S()), p.z, SPOKEN[lang()]].filter(Boolean).join(" · ");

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
      tongues = Object.keys(S().pics).filter((l) => SPOKEN[l]);
    menu("show", mode(), (v) => sizes > 1 || v === mode());
    menu(
      "language",
      lang(),
      (v) => tongues.includes(v),
      (v) => (v || "").toUpperCase(),
    );
    $("language").hidden = tongues.length < 2;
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

  // Steps: each session, its journeys, and the steps of the one open.
  function paintSteps() {
    const rows = [];
    D.journeys.forEach((g, j) => {
      if (!j || D.journeys[j - 1].team !== g.team)
        rows.push(el("h2", "", g.team));
      const b = button("pk-row journey", { j, i: 0 });
      const name = [g.site, g.journey].filter(Boolean).join(" · ");
      b.title = name;
      b.setAttribute("aria-expanded", String(j === at.j));
      b.append(
        el("span", "name", name),
        el("span", "count", `· ${g.steps.length}`),
      );
      rows.push(b);
      if (j === at.j)
        g.steps.forEach((s, i) => {
          const r = button(`pk-row step${i === at.i ? " on" : ""}`, {
            j,
            i,
            step: "",
          });
          r.title = label(s);
          if (i === at.i) r.setAttribute("aria-current", "step");
          if (s.n) r.append(el("span", "dim", s.n));
          r.append(el("span", "name", s.title || "Picture"));
          rows.push(r);
        });
    });
    $("steps").replaceChildren(...rows);
    $("steps").querySelector(".on").scrollIntoView({ block: "nearest" });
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
          const b = button("pp-thumb", { j: at.j, i, step: "" }),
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

  // ---- the stage: each picture whole, or as wide as the stage --------------------------

  function paintStage() {
    const stage = $("view"),
      w = stage.clientWidth,
      h = stage.clientHeight;
    if (!w || !h) return;
    const shown = pics().filter((p) => !full || p.z === full),
      gap = small() ? 10 : 16,
      cap = small() ? 22 : 24;
    const W = w - gap * 2,
      H = h - gap * 2,
      column = layout === "Column",
      two = shown.length > 1;
    const narrow = small() || W < 680,
      caption = narrow ? 118 : 192,
      across = two && !column;
    const ratio = (p) => (p.w || 1) / (p.h || 1);
    let high =
      (two && column ? (H - gap) / 2 : H) - cap - (narrow && across ? 16 : 0);
    // Side by side, both take one height: the one that lets the pair fill the width, its captions kept whole.
    if (across) {
      const [a, b] = shown.map(ratio),
        room = W - gap;
      high = Math.min(high, room / (a + b), (room - caption) / Math.max(a, b));
    }
    const sheet = el("div", `sheet${column ? " column" : ""}`);
    sheet.style.setProperty("--gap", `${gap}px`);
    for (const p of shown) {
      const tall = Math.max(
          1,
          dragged || (full ? W / ratio(p) : Math.min(high, W / ratio(p))),
        ),
        wide = tall * ratio(p);
      const figure = el("figure"),
        border = el("div", "border"),
        photo = button("pp-fw photo", { photo: p.z }),
        said = el("figcaption");
      if (across) figure.style.minWidth = `${caption}px`;
      photo.classList.toggle("full", !!full);
      photo.classList.toggle("pan", zoom > 100);
      photo.title =
        (full ? "Show whole" : "Fill width") +
        (zoom > 100 ? " · Drag to move" : "");
      photo.setAttribute(
        "aria-label",
        `${full ? "Show whole" : "Fill width"} · ${p.z}`,
      );
      Object.assign(photo.style, {
        width: `${wide}px`,
        height: `${tall}px`,
        backgroundImage: `url("${src(p)}")`,
        backgroundSize: `${zoom}% ${zoom}%`,
      });
      border.append(photo);
      place(photo, p.z);
      if (!two) {
        const grip = el("span", "pp-grip");
        grip.title = "Drag to resize. Double-click to fit.";
        border.append(grip);
      }
      said.append(
        `${p.w} × ${p.h}`,
        narrow && across ? el("br") : " · ",
        [SPOKEN[lang()], p.time, full && "Full width"]
          .filter(Boolean)
          .join(" · "),
      );
      figure.append(border, said);
      sheet.append(figure);
    }
    stage.replaceChildren(sheet);
  }
  // Where a zoomed picture sits in its frame, never past its own edge.
  function place(photo, z) {
    const spare = Math.max(0, zoom / 100 - 1) / 2,
      to = moved[z] || { x: 0, y: 0 };
    const w = parseFloat(photo.style.width) * spare,
      h = parseFloat(photo.style.height) * spare;
    const x = clamp(to.x, -w, w),
      y = clamp(to.y, -h, h);
    moved[z] = { x, y };
    photo.style.backgroundPosition = `calc(50% + ${x}px) calc(50% + ${y}px)`;
  }
  function refit() {
    full = "";
    dragged = 0;
    moved = {};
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
      if (tab === "steps") paintSteps();
      else paintNotes();
    }
    paintInfo();
    paintGallery();
    paintStage();
    keep();
  }

  // ---- moving -------------------------------------------------------------------------

  function go(j, i, step = true) {
    at = { j, i };
    refit();
    if (small() && step) tray = false;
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
    if (d.photo) return; // its own press, below: a drag is never one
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
    } else if (d.j) go(+d.j, +d.i, "step" in d);
    else if (d.aim) {
      aimed = d.aim;
      paintNotes();
    } else if (d.recall) {
      const to = find(d.recall);
      if (!to) return live.said("That picture is gone.");
      if (to.l) speaks = to.l;
      show = aimed = to.z;
      go(to.j, to.i);
    } else if (d.v) {
      const menu = t.closest("details");
      menu.open = false;
      if (menu.id === "show") {
        show = d.v;
        if (d.v !== "Both") aimed = d.v;
      } else if (menu.id === "language") speaks = d.v;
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

  // A press on a picture fills the width, and a drag moves a zoomed one. The grip resizes its frame.
  let held = null,
    tapped = 0;
  document.addEventListener("pointerdown", (e) => {
    const photo = e.target.closest?.("[data-photo]"),
      grip = e.target.closest?.("#view .pp-grip");
    held = null;
    if (!(photo || grip) || !e.isPrimary || e.button) return;
    const box = grip ? grip.parentNode.querySelector("[data-photo]") : photo,
      r = box.getBoundingClientRect();
    if (grip) e.preventDefault();
    // The page's own zoom, home's, counts a drag in other pixels than the page's.
    held = {
      grip,
      box,
      z: box.dataset.photo,
      x: e.clientX,
      y: e.clientY,
      by: r.width / box.offsetWidth || 1,
      tall: box.offsetHeight,
      ratio: box.offsetWidth / box.offsetHeight,
      from: { ...moved[box.dataset.photo] },
      far: false,
    };
    (grip || photo).setPointerCapture(e.pointerId);
  });
  document.addEventListener("pointermove", (e) => {
    if (!held) return;
    const x = (e.clientX - held.x) / held.by,
      y = (e.clientY - held.y) / held.by;
    if (Math.hypot(x, y) > 3) held.far = true;
    if (!held.far) return;
    if (!held.grip) {
      if (zoom > 100) {
        moved[held.z] = { x: held.from.x + x, y: held.from.y + y };
        place(held.box, held.z);
      }
      return;
    }
    const p = pics().find((q) => q.z === held.z);
    dragged = clamp(
      held.tall + (Math.abs(x) > Math.abs(y) ? x / held.ratio : y),
      Math.max(44, 44 / held.ratio),
      (p.h || 1) * 3,
    );
    held.box.style.height = `${dragged}px`;
    held.box.style.width = `${dragged * held.ratio}px`;
    place(held.box, held.z);
  });
  document.addEventListener("pointerup", (e) => {
    const h = held;
    held = null;
    if (!h || h.far) {
      tapped = 0;
      return;
    }
    if (h.grip) {
      if (tapped && e.timeStamp - tapped < 400) {
        refit();
        paint();
        tapped = 0;
      } else tapped = e.timeStamp;
    }
  });
  document.addEventListener("pointercancel", () => {
    held = null;
  });
  // The browser's own click on a picture comes after its pointerup, and from the keyboard with no pointer at all.
  let dragging = false;
  document.addEventListener(
    "pointerup",
    () => {
      setTimeout(() => {
        dragging = false;
      });
    },
    true,
  );
  document.addEventListener("pointermove", () => {
    if (held?.far) dragging = true;
  });
  document.addEventListener("click", (e) => {
    const photo = e.target.closest("[data-photo]");
    if (!photo || dragging) return;
    const was = full;
    stop();
    refit();
    if (!was) {
      full = photo.dataset.photo;
      aimed = full;
    }
    paint();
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
      if ($("shots") && standing && !held) {
        dragged = 0;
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
        for (const [l, by] of Object.entries(s.pics)) {
          for (const z of SIZES)
            if (by[z] && !--k) {
              if (l) speaks = l;
              if (Object.keys(by).length > 1) show = z;
              stop();
              return go(j, i);
            }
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
        tab = tab,
        tray = tray,
        gallery = gallery,
      } = was);
      speed = D.speeds[was.speed] ? was.speed : 0;
      const to = find(was.file);
      if (to) at = { j: to.j, i: to.i };
      if (was.playing) play();
    }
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
