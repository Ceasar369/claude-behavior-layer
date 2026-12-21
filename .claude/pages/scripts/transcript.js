/* transcript.js — the Transcript tab's own script, on the contract. */
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const escapes = { "&": "&amp;", "<": "&lt;", '"': "&quot;" };
  const esc = (s) => String(s ?? "").replace(/[&<"]/g, (c) => escapes[c]);
  const nap = (ms) => new Promise((f) => setTimeout(f, ms));
  const PHONE = matchMedia("(hover: none) and (pointer: coarse)").matches;
  let D = { base: location.pathname, icons: {}, skills: [] };
  const find = (selector) => document.querySelector(selector);
  const input = (w) => w.dispatchEvent(new Event("input", { bubbles: true }));
  const watch = (fn, ...ids) => {
    const observer = new ResizeObserver(fn);
    for (const id of ids) observer.observe($(id));
  };

  const bottom = () => {
    const s = $("scroll");
    s.scrollTop = s.scrollHeight;
  };
  let stuck = true,
    share = 0;
  // Reflow fires scroll first. Preserve the reader's fraction or stay pinned.
  addEventListener("ws-zoom", () => {
    const was = stuck,
      at = share;
    requestAnimationFrame(() => {
      if (was) bottom();
      else $("scroll").scrollTop = at * $("scroll").scrollHeight;
      stuck = was;
    });
  });

  // Wide tables and fences fade only where more waits.
  const WIDE = ".fence pre, .fence .grid";
  function fade(p) {
    const more = p.scrollLeft + p.clientWidth < p.scrollWidth - 2;
    p.parentNode.classList.toggle("more", more);
  }
  const fences = () => document.querySelectorAll(WIDE).forEach(fade);
  function scrolled({ target: t }) {
    if (t === $("scroll")) {
      stuck = t.scrollTop + t.clientHeight >= t.scrollHeight - 48;
      share = t.scrollTop / (t.scrollHeight || 1);
      jumps();
      bar();
    } else if (t.matches?.(WIDE)) fade(t);
  }
  document.addEventListener("scroll", scrolled, true);

  // A redraw replaces rows. Keep open IDs and cache only finished calls.
  const open = new Set(),
    got = new Map();
  function unfold(b, on) {
    const { id } = b.dataset;
    const box = b.nextElementSibling;
    b.setAttribute("aria-expanded", on);
    if (on) open.add(id);
    else open.delete(id);
    if (!box?.matches(".detail, .sub")) return;
    box.hidden = !on;
    if (on && box.matches(".detail") && !box.dataset.got) load(id, box);
  }
  async function load(id, box) {
    box.dataset.got = "1";
    try {
      let html = got.get(id);
      if (html === undefined) {
        const r = await fetch(`${D.base}/step/${encodeURIComponent(id)}`);
        if (!r.ok) throw r;
        html = await r.text();
      }
      box.innerHTML = html;
      if (!box.querySelector("[data-live]")) got.set(id, html);
      fences();
    } catch (_e) {
      delete box.dataset.got;
    }
  }
  function reopen() {
    for (const box of $("turns").querySelectorAll(".detail:not([hidden])")) {
      if (box.querySelector("[data-live]"))
        load(box.previousElementSibling.dataset.id, box);
    }
    for (const id of open) {
      const b = find(`#turns .row[data-id="${CSS.escape(id)}"]`);
      if (b && (!expanded(b) || b.nextElementSibling?.hidden)) unfold(b, true);
    }
  }
  const expanded = (row) => row.getAttribute("aria-expanded") === "true";

  let held = [],
    busy = false;
  const empty = () => !$("words").value.trim() && !held.length;
  const stopping = () => $("tx").dataset.claude === "busy" && empty();
  function ready() {
    const b = $("send"),
      stop = stopping();
    b.textContent = stop ? "Stop" : "Send";
    b.classList.toggle("stop", stop);
    b.classList.toggle("busy", busy);
    b.disabled = busy || (empty() && !stop);
    $("box").classList.toggle("typed", !!$("words").value);
  }
  const say = (s) => {
    const why = $("why");
    why.textContent = s;
    why.hidden = !s;
  };
  // Hidden frames lack width. Rewrap on resize, capped at 40% of the
  // transcript. Ignore the resize caused by setting our own height.
  let room = "";
  function grow(resized = false) {
    const w = $("words"),
      height = $("tx").clientHeight;
    const now = `${w.clientWidth}x${height}`;
    if (resized && now === room) return;
    room = now;
    const min = parseFloat(getComputedStyle(w).minHeight) || 44;
    const cap = Math.max(min, Math.round(height * 0.4));
    w.style.height = "auto";
    w.style.height = `${Math.min(w.scrollHeight + 4, cap)}px`;
  }
  const image = (file) => file.type.startsWith("image/");
  function chip({ file, url }, i) {
    const name = esc(file.name);
    const icon = image(file)
      ? `<img src="${url}" alt="">`
      : `<span class="fi">${D.icons.file}</span>`;
    return `<span class="chipf">${icon}<span class="nm">${name}</span><button class="b0 x" data-i="${i}" aria-label="Remove ${name}">${D.icons.x}</button></span>`;
  }
  function chips() {
    $("att").hidden = !held.length;
    $("att").innerHTML = held.map(chip).join("");
    ready();
  }
  // Prefix matches precede other hits. Escape hides the menu until input.
  let rows = [],
    at = 0,
    dismissed = false;
  function slash(hide = dismissed) {
    dismissed = hide;
    const query = /^\/([\w:-]*)$/.exec($("words").value);
    rows = [];
    if (query && !hide) {
      const q = query[1].toLowerCase();
      rows = D.skills.filter(([name]) => name.includes(q));
      rows.sort(([a], [b]) => b.startsWith(q) - a.startsWith(q));
    }
    list(0);
  }
  function skill([name, hint], i) {
    const on = i === at ? " on" : "";
    return `<button class="b0 sk${on}" data-i="${i}" tabindex="-1"><b>/${esc(name)}</b><span>${esc(hint)}</span></button>`;
  }
  function list(index) {
    at = index;
    $("menu").hidden = !rows.length;
    $("menu").innerHTML = rows.map(skill).join("");
    find("#menu .on")?.scrollIntoView({ block: "nearest" });
  }
  const pick = (i) => fill(`/${rows[i][0]} `);
  function fill(text) {
    const w = $("words");
    w.value = text;
    input(w);
    rows = [];
    list(0);
    w.focus();
    w.setSelectionRange(text.length, text.length);
  }
  // The app chat's draft_reply, through home: its words fill the box, unsent.
  // Home keeps the draft until this page says it took it.
  addEventListener("ws-draft", (e) => {
    fill(e.detail);
    if (parent !== window) parent.postMessage({ ws: 1, drafted: 1 }, "*");
  });

  // On my Mac, the up arrow in an empty box brings back my last line, again
  // the one before; the down arrow returns. Only an untouched line moves on.
  let back = -1;
  function recall(up) {
    const lines = [...document.querySelectorAll("#turns .turn.mine .said")]
      .map((s) => s.textContent.trim())
      .filter((s, i, all) => s && s !== all[i - 1])
      .reverse();
    const next = back + (up ? 1 : -1);
    if (next < -1 || next >= lines.length) return false;
    if ($("words").value !== (back < 0 ? "" : lines[back])) return false;
    fill(lines[next] ?? "");
    back = next;
    dismissed = true;
    return true;
  }

  document.addEventListener("input", (e) => {
    if (e.target.id !== "words") return;
    back = -1;
    slash(false);
    grow();
    ready();
    say("");
    $("send").classList.remove("gone");
  });
  function suggest() {
    const tip = find("#offer .hint");
    if (!tip || $("words").value) return false;
    fill(tip.dataset.text);
    return true;
  }
  // Return sends on Mac only. Stop always requires a click.
  document.addEventListener("keydown", (e) => {
    if (e.target.id !== "words" || e.isComposing) return;
    const { key, shiftKey, altKey, ctrlKey, metaKey } = e;
    const plain = !(shiftKey || altKey || ctrlKey || metaKey);
    const arrow = key === "ArrowUp" || key === "ArrowDown";
    if (plain && rows.length && (arrow || /^(Tab|Enter|Escape)$/.test(key))) {
      if (key === "Escape") slash(true);
      else if (arrow)
        list((at + (key === "ArrowUp" ? -1 : 1) + rows.length) % rows.length);
      else pick(at);
    } else if (PHONE) return;
    else if (plain && arrow) {
      if (!recall(key === "ArrowUp")) return;
    } else if (plain && (key === "Tab" || key === "ArrowRight")) {
      if (!suggest()) return;
    } else if (key === "Enter" && !shiftKey && !altKey && !ctrlKey) {
      if (!stopping()) sendIt();
    } else return;
    e.preventDefault();
  });

  // Home preloads hidden frames. Defer pane reads until ours has width.
  // Suggestions may lag a turn, and Close may precede the actual choices.
  let reading = 0,
    unread = false;
  function asking() {
    const hint = PHONE ? "Type" : "Type or dictate";
    const answer = PHONE ? "Or answer" : "Or answer in your own words";
    $("words").placeholder = find("#offer .ask") ? answer : hint;
  }
  async function looking() {
    if (!innerWidth) {
      unread = true;
      return;
    }
    const ticket = ++reading,
      now = $("tx").dataset.claude;
    if (!now) {
      $("offer").replaceChildren();
      asking();
      return;
    }
    const retry = now === "idle" || now === "waiting";
    for (const delay of retry ? [0, 1500, 4000] : [0]) {
      if (delay) await nap(delay);
      if (ticket !== reading) return;
      try {
        const r = await fetch(`${D.base}/pane`);
        if (!r.ok || ticket !== reading) return;
        const t = document.createElement("template");
        t.innerHTML = await r.text();
        $("offer").replaceChildren(
          ...t.content.getElementById("offer").childNodes,
        );
        // A dialog hides the mode. Keep the last one until it returns.
        const m = t.content.getElementById("mode");
        if (m) {
          $("modev").textContent = m.textContent;
          $("mode").hidden = false;
        }
        asking();
        if (find("#offer .hint, #offer .ch[data-n]")) return;
      } catch (_e) {
        return;
      }
    }
  }
  const silent = "1100 did not answer.";
  async function paneAction(b) {
    const mode = b.id === "mode",
      n = b.dataset.n;
    const action = n ? { act: "answer", n } : { act: mode ? "mode" : "close" };
    for (const item of mode ? [b] : b.parentNode.querySelectorAll(".ch"))
      item.disabled = true;
    const { ok, said } = await live.post(action);
    if (!ok) {
      say(ok === null ? silent : said);
      if (!mode && ok === false) looking();
    } else if (mode) {
      await nap(500);
      await looking();
    } else $("offer").replaceChildren();
    if (mode) b.disabled = false;
  }

  // A picture pasted, on my Mac or my phone, is held as the paperclip holds it.
  addEventListener("paste", (e) => {
    const pics = [...(e.clipboardData?.files || [])].filter(image);
    if (pics.length) {
      e.preventDefault();
      hold(pics);
    }
  });

  // Mac dictation needs a focused field. Home hands it back through
  // holdCursor. Allow a double-click first, and respect selections,
  // other fields and the frame beside us.
  const field = (el) =>
    el?.matches("input, textarea, select, [contenteditable]");
  function holdCursor() {
    if (!innerWidth || field(document.activeElement))
      return document.activeElement === $("words");
    const s = getSelection();
    if (s && !s.isCollapsed) return false;
    try {
      const at = parent !== window && parent.document.activeElement;
      if (at && (field(at) || (at.tagName === "IFRAME" && at !== frameElement)))
        return false;
      $("words").focus({ preventScroll: true });
    } catch (_e) {
      return false;
    }
    return true;
  }
  let settle = 0;
  addEventListener("click", () => {
    if (PHONE) return;
    clearTimeout(settle);
    settle = setTimeout(holdCursor, 500);
  });

  document.addEventListener("pointerdown", (e) => {
    if (e.target.closest?.("#menu")) e.preventDefault();
  });

  // Store Info per device. The unrestricted file input also offers
  // Photo Library and Camera on iOS.
  function info(open) {
    if (!$("inf")) return;
    try {
      open ??= !!localStorage.getItem("info-open");
      localStorage.setItem("info-open", open ? "1" : "");
    } catch (_e) {
      open ??= false;
    }
    $("inf").classList.toggle("open", open);
    $("itab").setAttribute("aria-expanded", open);
  }

  // Use offsetTop in scrollTop's pixels. Home's zoom scales bounding rects.
  // After the last prompt the down arrow goes to the foot.
  function aims() {
    const s = $("scroll"),
      now = s.scrollTop,
      last = s.scrollHeight - s.clientHeight;
    const top = s.offsetTop + (parseFloat(getComputedStyle(s).paddingTop) || 0);
    const all = [...s.querySelectorAll(".turn.you")]
      .map((t) => Math.min(last, Math.max(0, t.offsetTop - top)))
      .concat(last);
    return {
      first: now > 2 ? 0 : undefined,
      prev: all.findLast((a) => a < now - 2),
      next: all.find((a) => a > now + 2),
      last: now < last - 2 ? last : undefined,
    };
  }
  function jumps() {
    if (!$("prev")) return;
    for (const [id, target] of Object.entries(aims()))
      $(id).disabled = target === undefined;
  }
  function bar() {
    const s = $("scroll"),
      b = $("tsb"),
      room = s.clientHeight,
      past = s.scrollHeight - room;
    b.classList.toggle("on", past > 1);
    if (past <= 1) return;
    const h = Math.max(PHONE ? 44 : 24, (room * room) / s.scrollHeight);
    b.style.top = `${s.offsetTop}px`;
    b.style.height = `${room}px`;
    b.firstChild.style.height = `${h}px`;
    b.firstChild.style.top = `${((room - h) * s.scrollTop) / past}px`;
  }
  // A press on the thumb drags it; one beside it brings the thumb there first.
  function drag(e) {
    const s = $("scroll"),
      b = $("tsb"),
      thumb = b.firstChild,
      r = b.getBoundingClientRect(),
      k = r.height / b.offsetHeight || 1,
      len = thumb.offsetHeight,
      from = e.clientY;
    if (e.button !== 0) return;
    e.preventDefault();
    const per = () =>
      (s.scrollHeight - s.clientHeight) / (b.offsetHeight - len || 1);
    if (e.target !== thumb)
      s.scrollTop = ((from - r.top) / k - len / 2) * per();
    const at = s.scrollTop;
    let moved = false;
    b.setPointerCapture(e.pointerId);
    b.classList.add("drag");
    b.onpointermove = (m) => {
      moved ||= Math.abs(m.clientY - from) > 4;
      if (moved) s.scrollTop = at + ((m.clientY - from) / k) * per();
    };
    b.onpointerup = b.onpointercancel = (u) => {
      b.onpointermove = b.onpointerup = b.onpointercancel = null;
      b.classList.remove("drag");
      if (PHONE && !moved && u.type === "pointerup") through(u);
    };
  }
  // The phone's thumb is wider than it looks: a tap on it presses what it covers.
  function through({ clientX, clientY }) {
    $("tsb").classList.remove("on");
    const under = document.elementFromPoint(clientX, clientY);
    bar();
    under?.closest("button, a")?.click();
  }
  function hold(files) {
    for (const file of files)
      held.push({ file, url: URL.createObjectURL(file) });
    chips();
  }
  document.addEventListener("change", (e) => {
    if (e.target.id !== "pick") return;
    hold([...e.target.files]);
    e.target.value = "";
  });
  const b64 = (f) =>
    new Promise((ok, no) => {
      const r = new FileReader();
      r.onload = () => ok(String(r.result).split(",")[1] || "");
      r.onerror = no;
      r.readAsDataURL(f);
    });
  // Remove only the submitted snapshot. New words and files can arrive
  // while sending. A refusal keeps the whole draft.
  async function sendIt() {
    const b = $("send"),
      w = $("words");
    if (b.disabled) return;
    const stop = b.classList.contains("stop");
    const text = stop ? "" : w.value,
      went = stop ? [] : [...held];
    busy = true;
    ready();
    b.classList.remove("gone", "done");
    say("");
    try {
      const data = new URLSearchParams(
        stop ? { act: "stop" } : { act: "send", text },
      );
      for (const h of went) {
        data.append("name", h.file.name);
        data.append("data", await b64(h.file));
      }
      const { ok, said } = await live.post(data);
      if (!ok) {
        say(ok === null ? silent : said);
        b.classList.toggle("gone", ok === false);
        return;
      }
      if (w.value.startsWith(text))
        w.value = w.value.slice(text.length).trimStart();
      if (w.value) input(w);
      else live.sent(w);
      slash();
      for (const h of went) URL.revokeObjectURL(h.url);
      held = held.filter((h) => !went.includes(h));
      chips();
      grow();
      b.classList.add("done");
      setTimeout(() => b.classList.remove("done"), 1500);
    } catch (_e) {
      say(silent);
    } finally {
      busy = false;
      ready();
    }
  }

  // Send after Type presses Return alone.
  async function handed(b) {
    const pair = b.parentElement,
      sent = !!b.dataset.send;
    const only = sent && pair.dataset.typed ? "return" : "";
    const got = await live.pressed(
      b,
      { act: "hand", key: pair.dataset.hand, send: sent ? "yes" : "", only },
      { word: sent ? "" : "Typed", not: "Not typed" },
    );
    if (!got.ok) return;
    if (sent) delete pair.dataset.typed;
    else pair.dataset.typed = "1";
  }

  function picture(src) {
    const viewer = $("viewer"),
      img = viewer.querySelector("img");
    viewer.hidden = !src;
    if (src) img.src = src;
    else img.removeAttribute("src");
  }
  document.addEventListener("click", ({ target }) => {
    // A tap anywhere on the viewer closes it.
    if (target.closest?.("#viewer")) return picture();
    const b = target.closest?.("button");
    if (!b || b.disabled) return;
    if (b.closest("#scroll")) {
      if (b.matches(".pic")) picture(b.dataset.src);
      else if (b.matches(".cp")) copied(b);
      else if (b.matches(".row")) unfold(b, !expanded(b));
      else if (b.matches(".group[data-hand] > button")) handed(b);
      return;
    }
    if (b.id === "itab") info(!$("inf").classList.contains("open"));
    else if (b.id === "clip") $("pick").click();
    else if (b.closest(".inf .moves")) {
      const y = aims()[b.id];
      if (y !== undefined) $("scroll").scrollTop = y;
    } else if (b.id === "mode" || b.matches("#offer .ch")) paneAction(b);
    else if (b.id === "send") sendIt();
    else if (b.matches("#menu .sk")) pick(b.dataset.i);
    else if (b.matches("#att .x")) {
      URL.revokeObjectURL(held.splice(+b.dataset.i, 1)[0].url);
      chips();
    } else if (b.matches("#offer .hint")) fill(b.dataset.text);
  });

  // iOS gives a framed page no home-bar band, so the home's own is measured.
  // It is the glass's pixels, and this page's own are home's zoom of them.
  function inset() {
    let band = 0;
    try {
      const doc = parent !== window ? parent.document : document,
        probe = doc.createElement("div");
      probe.style.cssText =
        "position:fixed;left:0;bottom:0;width:0;visibility:hidden;" +
        "height:env(safe-area-inset-bottom, 0px)";
      doc.body.appendChild(probe);
      band = probe.offsetHeight;
      probe.remove();
    } catch (_e) {}
    const zoom = parseFloat(document.documentElement.style.zoom) || 1;
    document.documentElement.style.setProperty("--ib", `${band / zoom}px`);
  }
  for (const event of ["ws-zoom", "orientationchange"])
    addEventListener(event, inset);
  addEventListener("resize", () => {
    inset();
    if (unread && innerWidth) {
      unread = false;
      looking();
    }
  });

  function layout() {
    if (stuck) bottom();
    fences();
  }
  let claude;
  function refresh() {
    info();
    try {
      D = JSON.parse($("tdata").textContent);
    } catch (_e) {}
    if (claude === undefined) {
      inset();
      asking();
      // A late pane hint can fire scroll before first paint and clear stuck.
      requestAnimationFrame(() => {
        bottom();
        fences();
      });
    } else {
      reopen();
      layout();
      jumps();
      bar();
    }
    ready();
    const now = $("tx").dataset.claude;
    if (now !== claude || now === "waiting") looking();
    claude = now;
    // A chart arriving at the newest turn keeps the reader there.
    charts().then(() => {
      if (stuck) bottom();
    });
  }
  live.ready(() => {
    watch(layout, "scroll");
    watch(jumps, "scroll", "turns");
    watch(bar, "scroll", "turns");
    $("tsb").addEventListener("pointerdown", drag);
    watch(() => grow(true), "words", "tx");
    // Home and the page both route Mac typing, paste and Tab here.
    anywhere((text) => {
      const w = $("words");
      w.focus();
      w.setRangeText(text, w.value.length, w.value.length, "end");
      input(w);
      return true;
    }, suggest);
    // Restore the draft before taking focus. A focused field skips restore.
    if (!PHONE) {
      window.holdCursor = holdCursor;
      queueMicrotask(holdCursor);
    }
    refresh();
  });
  live.drawn(refresh);
})();
