/* clarify.js — the clarify page's own script, on the contract. */
(() => {
  "use strict";
  const PHONE = matchMedia("(hover: none) and (pointer: coarse)").matches;
  const HINT =
    ": type or paste anywhere. Return moves on, your side note last, and sends from there. Shift+Return makes a new line.";
  const $ = (id) => document.getElementById(id);
  const main = () => document.querySelector("main");
  const section = (n) => $(`t-${n}`);
  // The side note's box is named for its wave, fb-note-2, so it is found by its data-n.
  const boxOf = (n) =>
    n === "note"
      ? document.querySelector('textarea[data-n="note"]')
      : $(`fb-${n}`);

  /* The wave's answers as 1100 last drew them, and each Agree pressed
     that 1100 has not drawn yet. */
  let D = { wave: 0, sent: "", key: "", items: [] };
  const agreeing = {};
  /* Each switch pressed that 1100 has not drawn yet, and the words an
     Agree hid, which come back on Feedback while this page stays open. */
  const choosing = {};
  const kept = {};
  /* My side note on the whole wave: a box of its own, never an item. Send
     types it after its line. Its opinions are the notes sessions propose.
     It always shows, after the last item, so a scroll reaches it. */
  const NOTE = { n: "note", opinions: [] };
  const find = (n) => D.items.find((it) => it.n === String(n));
  const own = (n) => (n === "note" ? NOTE : find(n));
  const locked = (it) => it.status === "agreed";
  const agreed = (it) => locked(it) || (agreeing[it.n] ?? it.agree) === "yes";
  /* An item's side of its switch: Feedback while it holds words, or once
     pressed; else Agree, once agreed. Feedback wins over an agree a wave
     carries from before. */
  function side(words, agreed) {
    if (words) return "feedback";
    return agreed ? "agree" : "";
  }
  /* This page's own colours, per wave. Red: feedback given. Green: agreed.
     Grey: unanswered, Feedback pressed with no words included. */
  function answer(it) {
    const box = boxOf(it.n);
    const value = box?.value ?? it.feedback ?? "";
    const mode = choosing[it.n] ?? side(value, agreed(it));
    let colour = mode === "agree" ? "green" : "grey";
    if (mode === "feedback" && value) colour = it === NOTE ? "blue" : "red";
    return { box, value, mode, colour };
  }
  const answered = (it) => answer(it).colour !== "grey";
  const unanswered = () => D.items.filter((it) => !answered(it));
  const first = () => (D.items.find((it) => !answered(it)) ?? D.items[0])?.n;
  /* The side notes proposed that I neither took nor skipped, as 1100
     reads them. Send waits on each, as on an open item. */
  const waiting = () => NOTE.opinions.some((o) => o.open);

  /* cur is the item at the top, and part how far into it main shows, as a
     share of its height: what a zoom from home keeps. typing is the item
     whose box holds my cursor; the rail's outline follows it, else cur. */
  let cur = null,
    part = 0,
    typing = null;
  const at = () => typing || cur;
  const outline = () => at() && tab(at());
  function blurBox() {
    const a = document.activeElement;
    if (a?.closest?.(".fbx")) a.blur();
  }
  /* An item's top, under its rectangle, in main's scroll pixels. The visible
     rectangles agree across browsers; main's scale converts them to scroll
     pixels when home's zoom changes. */
  function placeOf(el) {
    const m = main();
    const rect = m.getBoundingClientRect();
    const scale = rect.height / m.offsetHeight || 1;
    const top = el.getBoundingClientRect().top - rect.top;
    return m.scrollTop + top / scale + el.clientTop - m.clientTop;
  }
  /* A number brings its item's top, under its rectangle, to the top of main.
     Each box and the room after the last item are sized first, for main as
     it stands. */
  function position(n, fraction = 0) {
    cur = n;
    part = fraction;
    reflow();
    const el = section(n);
    if (el) main().scrollTop = placeOf(el) + part * (el.offsetHeight || 0);
  }
  function go(k, focus = k === "note") {
    flush();
    position(String(k));
    /* A box Agree hides takes no cursor: mine leaves the box it was in,
       so a letter lands in the item now at the top. */
    if (focus) {
      const b = boxOf(cur);
      if (b && !b.closest(".fbx").hidden) b.focus({ preventScroll: true });
      else blurBox();
    }
    outline();
  }
  /* The item at the top follows the scroll: the last whose top sits within
     80px of main's top. */
  function spy() {
    const now = main().scrollTop;
    let to = D.items[0]?.n;
    for (const it of [...D.items, NOTE]) {
      const el = section(it.n);
      if (el?.offsetHeight && placeOf(el) - now <= 80) to = it.n;
    }
    const el = to && section(to);
    part = el?.offsetHeight ? (now - placeOf(el)) / el.offsetHeight : 0;
    if (to && to !== cur) {
      cur = to;
      outline();
    }
  }
  /* Each box, fitted again once main's width changes, since its words wrap
     anew, then the room after the last item. A frame home opens ahead,
     hidden, has no width until it shows; home's zoom changes it too. */
  let wide = 0;
  function reflow() {
    const w = main().clientWidth;
    if (w !== wide) {
      wide = w;
      document.querySelectorAll(".fbx textarea").forEach(fit);
    }
    room();
  }
  /* Room after the last item, so a number brings even its top to the top. */
  function room() {
    const last = section("note");
    if (!last) return;
    const pad = parseFloat(getComputedStyle($("items")).paddingBottom) || 0;
    last.style.minHeight = main().clientHeight + last.clientTop - pad + "px";
  }

  /* A box is one line at rest. It opens while I type in it, or while it
     holds my answer, and grows with the text. */
  function fit(t) {
    const open = document.activeElement === t || !!t.value.trim();
    t.parentNode.classList.toggle("open", open);
    t.style.height = "auto";
    t.style.height = (open ? Math.max(t.scrollHeight + 4, 84) : 40) + "px";
  }
  function status(it, text, value) {
    const st = section(it.n)?.querySelector(".fbx .st");
    if (!st) return;
    if (D.sent) return label(st, "This wave is sent.");
    if (text) return label(st, text);
    if (it === NOTE) {
      const state = value ? "Saved" : "Optional";
      return label(st, `${state}. Send types it after your verdicts.`);
    }
    st.textContent = value
      ? "Saved. It counts as your answer."
      : "Anything you type counts as your answer.";
  }
  /* Paints what one answer changes, and leaves its box alone. My note is
     blue on the rail while it holds words, else grey, outlined blue while a
     session proposes one, and counts for no item. */
  function paint(it, redraw = false) {
    const { box, mode, value, colour: c } = answer(it);
    if (redraw && box) {
      if (!PHONE && !box.placeholder.endsWith(HINT))
        box.placeholder = box.placeholder.replace(/\.$/, "") + HINT;
      fit(box);
    }
    const rail = $(`r-${it.n}`);
    const note = it === NOTE;
    /* Sessions' opinions outline a number still grey: green when they all agree, red otherwise. */
    const hint = note ? waiting() && "blue" : c === "grey" && it.lean;
    if (rail) {
      rail.style.setProperty("--c", `var(--${c})`);
      rail.classList.toggle("g", c === "grey");
      rail.classList.toggle("hint", !!hint);
      rail.style.setProperty("--h", `var(--${hint || c})`);
    }
    const sec = !note && section(it.n);
    if (sec) {
      sec.style.setProperty("--c", `var(--${c})`);
      sec.querySelector(".chip").classList.toggle("g", c === "grey");
      switched(it, sec, mode, value);
    }
    if (redraw) status(it, pending?.n === it.n ? "Saving…" : "", value);
    else if (!note) sendButton();
  }

  /* A button's label, written only when it changes. Written again, even
     unchanged, it is a new text node, and WebKit drops a click whose press
     and release that write falls between: a redraw then loses my press. */
  const label = (b, text) => {
    if (b.textContent !== text) b.textContent = text;
  };

  /* An explaining item's Agree reads Understood. */
  function agreeLabel(it, lit) {
    if (locked(it)) return "Agreed before";
    if (it.kind === "explaining") return lit ? "✓ Understood" : "Understood";
    return lit ? "✓ Agreed" : "Agree";
  }
  /* An item's switch, as its answer stands: its side lit, its box shown
     on Feedback alone, and the dim line under words opening with agreed. */
  function switched(it, sec, m, w) {
    const box = sec.querySelector(".choice .fbx");
    const also = sec.querySelector(".choice .also");
    for (const b of sec.querySelectorAll("[data-choose]")) {
      const yes = b.dataset.choose === "agree";
      const lit = b.dataset.choose === m;
      b.className = lit ? "on " + (yes ? "g" : "r") : "";
      b.setAttribute("aria-checked", String(lit));
      b.disabled = !!D.sent || (yes && locked(it));
      if (yes) label(b, agreeLabel(it, lit));
    }
    if (box) box.hidden = m !== "feedback";
    const added = w.replace(/^\s*agreed[.,!:;\s]*/i, "").trim();
    if (also)
      also.hidden = !(m === "feedback" && /^\s*agreed\b/i.test(w) && added);
  }

  /* Send reads Sent, what is left, or Not typed when the last press typed
     nothing, its reason on hover. It spins while its line types. */
  let sending = false,
    gone = "";
  function sendButton() {
    const button = $("send");
    if (!button) return;
    const notes = waiting();
    const left = D.whole ? 0 : unanswered().length,
      lost = !D.sent && !left && !notes && gone;
    button.disabled = !!D.sent || left > 0 || notes || sending;
    button.classList.toggle("sent", !!D.sent);
    button.classList.toggle("gone", !!lost);
    button.classList.toggle("busy", sending);
    button.title = lost || "";
    if (D.sent) return label(button, "Sent");
    if (left) return label(button, `Send · ${left} left`);
    if (notes) return label(button, "Send · side note left");
    label(button, lost ? "Not typed" : "Send");
  }

  /* Every keystroke is the answer. It is posted half a second after the
     last one, and at once when I leave the box or press Send. Each save
     waits for the one before, so they land in the order I typed them. */
  let pending = null,
    timer = 0,
    saving = Promise.resolve();
  function queue(form, done) {
    saving = saving.then(() => live.post(form)).then(done);
    return saving;
  }
  /* A save that never landed says so, and is tried again with the next
     keystroke or the next flush. Words that landed wait no more. */
  function flush() {
    clearTimeout(timer);
    if (!pending) return saving;
    const it = pending;
    const t = boxOf(it.n);
    const text = t?.value ?? "";
    pending = null;
    const form =
      it === NOTE ? { act: "note", text } : { act: "feedback", n: it.n, text };
    return queue(form, (got) => {
      if (got.ok) {
        if (t?.value === text) live.sent(t);
        return status(it, "", answer(it).value);
      }
      pending ??= it;
      const why =
        got.ok === false
          ? got.said
          : "1100 did not answer. It saves again as you type.";
      status(it, `Not saved: ${why}`);
    });
  }
  /* The next open item, else my side note: with all answered, every move
     on lands there. */
  function next(n) {
    const keys = unanswered().map((it) => it.n);
    return keys.find((k) => Number(k) > Number(n)) || keys[0] || "note";
  }
  /* An Agree, pressed: it shows at once, and is 1100's once 1100 draws it.
     Refused, it goes back, and the page says why. */
  function agreeTo(it, on) {
    agreeing[it.n] = on;
    queue({ act: "agree", n: it.n, on }, (got) => {
      if (got.ok) return;
      delete agreeing[it.n];
      delete choosing[it.n];
      paint(it);
      live.said(got.said);
    });
  }
  function input(t, value = t.value) {
    if (t.value !== value) t.value = value;
    t.dispatchEvent(new Event("input", { bubbles: true }));
  }
  /* One side of an item's switch, pressed. Neither moves my view. Agree
     hides its box, keeping its words for a change of mind, and clears its
     feedback. Feedback clears its agree, opens its box with the words an
     Agree hid, and puts my cursor there. */
  function choose(it, k, manual = false) {
    if (!it || it === NOTE || D.sent) return;
    const n = it.n;
    const { box: t, mode } = answer(it);
    if (locked(it) && k === "agree") return;
    /* A side of the switch, pressed by hand. Pressed while lit, it undoes:
       the item is unanswered and grey again, its agree or its words cleared
       on 1100, the words kept for a change of mind, as Agree keeps them. An
       item agreed in an earlier wave stays locked. */
    if (manual && !locked(it) && mode === k) k = "";
    const feedback = k === "feedback";
    if (!feedback && t?.value) {
      kept[n] = t.value;
      input(t, "");
      flush();
    }
    if (!feedback && t && document.activeElement === t) t.blur();
    choosing[n] = k;
    if (!locked(it) && (k === "agree") !== agreed(it))
      agreeTo(it, k === "agree" ? "yes" : "");
    if (feedback) {
      if (t && !t.value && kept[n]) input(t, kept[n]);
      delete kept[n];
    }
    paint(it);
    if (t && feedback) {
      t.focus({ preventScroll: true });
      fit(t);
    }
  }
  /* The press answers before any save: the button reads Taken and pulses
     once. 1100's own draw then keeps it, or the button goes back. */
  function taking(button) {
    if (!button || button.disabled) return;
    const was = button.textContent;
    button.textContent = "✓ Taken";
    button.classList.add("took");
    setTimeout(() => {
      button.classList.remove("took");
      if (button.isConnected && !button.disabled) button.textContent = was;
    }, 600);
  }
  /* Take it presses Agree, or writes one session's words as my feedback,
     still mine to edit. Like every press, it leaves my view where it is. A
     note taken is added under my side note's words, and stays there. */
  function takeIt(n, by, button) {
    const it = own(n);
    const p = it?.opinions?.find((o) => o.by === by);
    if (!p || D.sent) return;
    taking(button);
    if (p.v === "agree") return choose(it, "agree");
    const t = boxOf(n);
    if (!t) return;
    if (it !== NOTE) {
      choosing[n] = "feedback";
      input(t, p.words);
      // Saved at once, not after the typing pause, so 1100 draws Taken sooner.
      return flush();
    }
    const mine = t.value.trimEnd();
    const append = mine && !mine.includes(p.words.trim());
    input(t, append ? `${mine}\n${p.words}` : mine || p.words);
    flush();
    fit(t);
    t.focus({ preventScroll: true });
  }
  /* Send waits for the last keystroke to land, then for the page to stand
     as the wave's file does, so the session reads what I see. Only a line
     that typed reads Sent. Anything else says why. */
  async function send() {
    if (D.sent || sending || (!D.whole && unanswered().length)) return;
    if (waiting()) return go("note", false);
    sending = true;
    gone = "";
    live.said("");
    sendButton();
    await flush();
    await live.now();
    const got = await live.post({ act: "send", worn: D.key });
    sending = false;
    if (got.ok) D.sent = "yes";
    else {
      gone = got.said;
      live.said(gone);
    }
    stand();
  }
  /* The page, brought in line with the answers as they stand: each item's
     colours, its box and its line, then the tools. A sent wave takes no
     typing, so my cursor leaves its box: left there, live.js would keep
     its words over the next wave's. */
  function stand() {
    if (D.sent) blurBox();
    for (const it of [...D.items, NOTE]) paint(it, true);
    heldPictures.draw();
    sendButton();
    room();
  }
  /* 1100's answers, read again. An Agree it now draws is its own. */
  function read() {
    try {
      D = JSON.parse($("wave").textContent);
    } catch (_e) {}
    NOTE.opinions = D.notes || [];
    /* A switch 1100 now draws is its own. Feedback pressed with no words yet stays mine. */
    for (const n of Object.keys({ ...agreeing, ...choosing })) {
      const it = find(n);
      if (!it || it.agree === agreeing[n]) delete agreeing[n];
      if (!it || choosing[n] === side(it.feedback, it.agree === "yes"))
        delete choosing[n];
    }
  }
  /* A picture of a pair, pressed: its whole page at full size, over the
     items, scrolled to the part the item shows. */
  function openPage(b) {
    const d = $("page"),
      all = d.querySelector(".all"),
      from = b.querySelector("img"),
      img = d.querySelector("img");
    for (const a of ["src", "width", "height"])
      img.setAttribute(a, from.getAttribute(a));
    d.showModal();
    const [left, top] = b.dataset.at.split(",").map(Number);
    all.scrollTo(left, top);
  }
  document.addEventListener("click", (e) => {
    const shot = e.target.closest("#items .shot");
    if (shot) return openPage(shot);
    if (e.target.closest("#page .close")) return $("page").close();
    // An item's Copy: its lines in the wave file, through the shell's copied().
    const cp = e.target.closest("#items .item > .cp");
    if (cp) return copied(cp);
    const to = e.target.closest(
      "[data-go], #index .tab[data-k], [data-take], [data-skip], [data-choose], #send",
    );
    if (!to) return;
    const { skip, choose: choice, n, take, by, go: link, k } = to.dataset;
    // Skip: one proposed side note, left out. 1100 draws it skipped.
    if (skip !== undefined) {
      if (!D.sent) live.post({ act: "skip", by: skip });
    } else if (choice !== undefined) choose(find(n), choice, true);
    else if (to.id === "send") send();
    else if (take !== undefined) takeIt(take, by, to);
    else go(link || k);
  });
  function onBox(event, handle) {
    document.addEventListener(event, (e) => {
      const t = e.target.closest(".fbx textarea");
      if (t) handle(t, own(t.dataset.n), e);
    });
  }
  onBox("input", (t, it) => {
    if (!it) return;
    // Words typed are feedback: the switch turns to it.
    if (it !== NOTE && t.value) choosing[it.n] = "feedback";
    if (!D.sent) {
      pending = it;
      paint(it);
      status(it, "Saving…");
      clearTimeout(timer);
      timer = setTimeout(flush, 500);
    }
    fit(t);
  });
  /* On my Mac, Return in a box moves on, the cursor in the
     next open box. In my side note, with all answered, it sends. Shift+Return
     makes a new line. My phone's Return makes a new line. */
  onBox("keydown", (_, it, e) => {
    if (!it || PHONE || e.isComposing || e.key !== "Enter") return;
    if (e.shiftKey || e.altKey || e.ctrlKey || e.metaKey) return;
    e.preventDefault();
    const n = next(it.n);
    if (n === it.n && D.items.every(answered)) send();
    else go(n, true);
  });
  /* What my finger or mouse went down on. Its press takes the cursor out of
     a box first, and the box shrinks to its line: the screen moves back by
     what it lost, so what I press stays exactly where it sat. iOS takes the
     cursor out only after my finger lifts, so it is held until the click. */
  let pressed = null;
  document.addEventListener(
    "pointerdown",
    (e) => {
      pressed = e.target.closest?.("button, a, summary") || null;
    },
    true,
  );
  const drop = () => setTimeout(() => (pressed = null));
  document.addEventListener("click", drop);
  document.addEventListener("pointercancel", drop);
  function focus(t, active) {
    if (active) typing = t.dataset.n;
    else if (typing === t.dataset.n) typing = null;
    const held = !active && pressed?.isConnected ? pressed : null;
    const was = held?.getBoundingClientRect().top;
    fit(t);
    if (held) {
      const m = main();
      const scale = m.getBoundingClientRect().height / m.offsetHeight || 1;
      m.scrollTop += (held.getBoundingClientRect().top - was) / scale;
    }
    if (!active) flush();
    outline();
  }
  onBox("focusin", (t) => focus(t, true));
  onBox("focusout", (t) => focus(t, false));
  /* Home's zoom reflows the page under the same scrollTop, and the scroll it
     causes would move the item at the top. So, after the reflow, each chart
     fits again, and the item I was reading comes back as far into it as I was,
     still the one Agree and my typing go to. */
  addEventListener("ws-zoom", () => {
    const n = cur,
      into = part;
    requestAnimationFrame(() => {
      fitAll();
      position(n, into);
      outline();
    });
  });
  const hash = () => decodeURIComponent(location.hash.slice(1));
  /* Home shows an item, as the app chat asks: its number as the address's
     #, or told when the address already holds it. It lands once the frame
     has its size, at the zoom and width it has then. */
  function shown(want) {
    if (!find(want)) return;
    requestAnimationFrame(() => requestAnimationFrame(() => land(want, false)));
  }
  /* A landing measures the page, so it waits for the glass: a frame home
     opens ahead, hidden, has none, though WebKit still lays main out a few
     pixels wide. It lands once it shows. Settled, it lands again once the
     charts above it are drawn, unless I moved. */
  let owed = null;
  async function land(k, settled) {
    if (!innerWidth) {
      owed = [k, settled];
      return;
    }
    owed = null;
    go(k, false);
    if (!settled) return;
    await charts();
    if (cur === k && !typing) go(k, false);
  }
  addEventListener("hashchange", () => shown(hash()));
  addEventListener("message", ({ source, data }) => {
    if (source === parent && data?.ws && typeof data.place === "string")
      shown(data.place.replace(/^#/, ""));
  });
  addEventListener("beforeunload", flush);

  function target(typingText = false) {
    // A page open whole covers every box: no letter lands under it.
    if ($("page")?.open) return;
    const it = own(at());
    if (!it) return;
    const { box, mode } = answer(it);
    if (typingText && (box?.disabled || D.sent)) return;
    if (box && it !== NOTE && mode !== "feedback") choose(it, "feedback");
    return box;
  }
  live.ready(() => {
    read();
    if (!$("wave")) return;
    // A picture pasted lands as a letter typed anywhere does, below.
    heldPictures.on(D.nn, target, () => !!D.sent);
    stand();
    /* On my Mac, a letter or a paste anywhere on the page lands in the box of
       the item at the top, with no click, its switch turned to Feedback.
       Home hands it one landing on home itself, through typeIn. */
    anywhere((text) => {
      const t = target(true);
      if (!t) return false;
      t.focus();
      t.setRangeText(text, t.value.length, t.value.length, "end");
      input(t);
      return true;
    });
    main().addEventListener("scroll", spy, { passive: true });
    /* Main's own size is watched, so each box and the room after the last
       item follow the glass, home's rail and home's zoom alike, and a
       landing owed lands. */
    new ResizeObserver(() => {
      reflow();
      if (owed && innerWidth) land(...owed);
    }).observe(main());
    const want = hash();
    const landed = find(want) ? want : first();
    if (landed) land(landed, true);
    else charts();
  });
  /* 1100 changed the page: its answers are read again, and the page stands
     by them. An item gone from under me hands over to the first one open. */
  live.drawn(() => {
    read();
    stand();
    if (D.items.length && !own(cur)) go(first());
    else outline();
    charts();
  });
})();
