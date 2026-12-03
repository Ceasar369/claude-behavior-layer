/* clarify.js — the clarify page's own script, on the contract.

   1100 draws every item, tools/clarify-page.py's drawn(), and live.js puts
   each change in place. This script only moves about the page, saves my
   words as I type them, sends each press, and draws what the browser alone
   can: the charts, charts.js's, and each box's size.

   It reads my answers as 1100 last drew them from the page's #wave data.
   What I did since, and 1100 has not drawn yet, wins: a box's own words,
   and a switch just pressed. Each item ends on one switch, Agree or
   Feedback, never both: Agree hides its box, Feedback opens it. It touches the screen only from live.ready
   and live.drawn, and hears every click and key from the document, so an
   item 1100 draws later needs no wiring. */
(() => {
  'use strict';
  const PHONE = matchMedia('(hover: none) and (pointer: coarse)').matches;
  const NOT_TYPED = 'Not typed';
  const HINT = ': type or paste anywhere. Return moves on, your side note last, and sends from there. Shift+Return makes a new line.';
  const $ = id => document.getElementById(id);
  const main = () => document.querySelector('main');
  // The side note's box is named for its wave, fb-note-2, so it is found by its data-n.
  const boxOf = n => n === 'note' ? document.querySelector('textarea[data-n="note"]') : $('fb-' + n);

  /* The wave's answers as 1100 last drew them, and each Agree pressed
     that 1100 has not drawn yet. */
  let D = {wave: 0, sent: '', key: '', items: []};
  const agreeing = {};
  /* Each switch pressed that 1100 has not drawn yet, and the words an
     Agree hid, which come back on Feedback while this page stays open. */
  const choosing = {}, kept = {};
  const find = n => D.items.find(it => it.n === String(n));
  /* My side note on the whole wave: a box of its own, never an item. Send
     types it after its line. Its opinions are the notes sessions propose.
     opened is its rail entry pressed, on this wave. */
  const NOTE = {n: 'note', opinions: []};
  let opened = false;
  const own = n => n === 'note' ? NOTE : find(n);
  const locked = it => it.status === 'agreed';
  const words = it => { const t = boxOf(it.n); return t ? t.value : it.feedback || ''; };
  const agreed = it => locked(it) || (it.n in agreeing ? agreeing[it.n] : it.agree) === 'yes';
  /* An item's side of its switch: Feedback while it holds words, or once
     pressed; else Agree, once agreed. Feedback wins over an agree a wave
     carries from before. */
  const mode = it => it.n in choosing ? choosing[it.n] : words(it) ? 'feedback' : agreed(it) ? 'agree' : '';
  /* This page's own colours, per wave. Red: feedback given. Green: agreed.
     Grey: unanswered, Feedback pressed with no words included. */
  const colour = it => mode(it) === 'feedback' ? (words(it) ? 'red' : 'grey') : mode(it) === 'agree' ? 'green' : 'grey';
  const answered = it => colour(it) !== 'grey';
  /* Sessions' opinions outline a number still grey: green when they all agree, red otherwise. */
  const hint = it => !it.lean || answered(it) ? '' : it.lean;

  /* cur is the item at the top, and part how far into it main shows, as a
     share of its height: what a zoom from home keeps. typing is the item
     whose box holds my cursor; the rail's outline follows it, else cur. */
  let cur = null, part = 0, typing = null;
  const at = () => typing || cur;

  /* An item's top, under its rectangle, in main's scroll pixels. The visible
     rectangles agree across browsers; main's scale converts them to scroll
     pixels when home's zoom changes. */
  function placeOf(el) {
    const m = main(), mr = m.getBoundingClientRect(), er = el.getBoundingClientRect();
    const scale = mr.height / m.offsetHeight || 1;
    return m.scrollTop + (er.top - mr.top) / scale + el.clientTop - m.clientTop;
  }
  /* A number brings its item's top, under its rectangle, to the top of main.
     Each box and the room after the last item are sized first, for main as
     it stands. */
  function go(k, focus) {
    flush();
    cur = String(k);
    part = 0;
    if (cur === 'note') { opened = true; shut(); }
    reflow();
    const el = $('t-' + cur);
    if (el) main().scrollTop = placeOf(el);
    /* A box Agree hides takes no cursor: mine leaves the box it was in,
       so a letter lands in the item now at the top. */
    const b = boxOf(cur), a = document.activeElement;
    if (focus && b && !b.closest('.fbx').hidden) b.focus({preventScroll: true});
    else if (focus && a && a.closest && a.closest('.fbx')) a.blur();
    outline();
  }
  /* The item at the top follows the scroll: the last whose top sits within
     80px of main's top. */
  function spy() {
    const now = main().scrollTop;
    let to = (D.items[0] || {}).n;
    for (const it of [...D.items, NOTE]) {
      const el = $('t-' + it.n);
      if (el && el.offsetHeight && placeOf(el) - now <= 80) to = it.n;
    }
    const el = to && $('t-' + to);
    part = el && el.offsetHeight ? (now - placeOf(el)) / el.offsetHeight : 0;
    if (to && to !== cur) { cur = to; outline(); }
  }
  /* Each box, fitted again once main's width changes, since its words wrap
     anew, then the room after the last item. A frame home opens ahead,
     hidden, has no width until it shows; home's zoom changes it too. */
  let wide = 0;
  function reflow() {
    const w = main().clientWidth;
    if (w !== wide) { wide = w; document.querySelectorAll('.fbx textarea').forEach(fit); }
    room();
  }
  /* Room after the last item, so a number brings even its top to the top. */
  function room() {
    const items = document.querySelectorAll('#items .item:not(.shut)'), last = items[items.length - 1];
    if (!last) return;
    document.querySelectorAll('#items .item').forEach(e => { if (e !== last) e.style.minHeight = ''; });
    const pad = parseFloat(getComputedStyle($('items')).paddingBottom) || 0;
    last.style.minHeight = (main().clientHeight + last.clientTop - pad) + 'px';
  }
  function outline() {
    if (at()) tab(at());
  }

  /* A box is one line at rest. It opens while I type in it, or while it
     holds my answer, and grows with the text. */
  function fit(t) {
    const open = document.activeElement === t || !!t.value.trim();
    t.parentNode.classList.toggle('open', open);
    t.style.height = 'auto';
    t.style.height = (open ? Math.max(t.scrollHeight + 4, 84) : 40) + 'px';
  }
  function status(it, text) {
    const st = document.querySelector(`#t-${CSS.escape(it.n)} .fbx .st`);
    if (st) st.textContent = D.sent ? 'This wave is sent.' : text || (it === NOTE
      ? (words(it) ? 'Saved. Send types it after your verdicts.' : 'Optional. Send types it after your verdicts.')
      : words(it) ? 'Saved. It counts as your answer.' : 'Anything you type counts as your answer.');
  }
  /* The note's section shows once its rail entry is pressed, or while it
     holds words, a proposal or my cursor. */
  function shut() {
    const sec = $('t-note');
    if (sec) sec.classList.toggle('shut', !(opened || D.next || words(NOTE) || NOTE.opinions.length || typing === 'note'));
  }
  /* Paints what one answer changes, and leaves its box alone. My note is
     blue on the rail while it holds words, else grey, outlined blue while a
     session proposes one, and counts for no item. */
  function paint(it) {
    if (it === NOTE) {
      const rail = $('r-note'), c = words(NOTE) ? 'blue' : 'grey';
      if (rail) {
        rail.style.setProperty('--c', `var(--${c})`);
        rail.classList.toggle('g', c === 'grey');
        rail.classList.toggle('hint', waiting() > 0);
        rail.style.setProperty('--h', `var(--${waiting() ? 'blue' : c})`);
      }
      return;
    }
    const c = colour(it), rail = $('r-' + it.n), sec = $('t-' + it.n);
    if (rail) {
      rail.style.setProperty('--c', `var(--${c})`);
      rail.classList.toggle('g', c === 'grey');
      rail.classList.toggle('hint', !!hint(it));
      rail.style.setProperty('--h', `var(--${hint(it) || c})`);
    }
    if (sec) {
      sec.style.setProperty('--c', `var(--${c})`);
      sec.querySelector('.chip').classList.toggle('g', c === 'grey');
      switched(it, sec);
    }
    sendButton();
  }

  /* A button's label, written only when it changes. Written again, even
     unchanged, it is a new text node, and WebKit drops a click whose press
     and release that write falls between: a redraw then loses my press. */
  const label = (b, text) => { if (b.textContent !== text) b.textContent = text; };

  /* An item's switch, as its answer stands: its side lit, its box shown
     on Feedback alone, and the dim line under words opening with agreed. */
  function switched(it, sec) {
    const m = mode(it), box = sec.querySelector('.choice .fbx'), also = sec.querySelector('.choice .also');
    for (const b of sec.querySelectorAll('[data-choose]')) {
      const lit = b.dataset.choose === m;
      b.className = lit ? 'on ' + (m === 'agree' ? 'g' : 'r') : '';
      b.setAttribute('aria-checked', String(lit));
      b.disabled = !!D.sent || (b.dataset.choose === 'agree' && locked(it));
      /* An explaining item's Agree reads Understood. */
      const yes = it.kind === 'explaining' ? 'Understood' : 'Agree';
      if (b.dataset.choose === 'agree') label(b, locked(it) ? 'Agreed before' : lit ? '✓ ' + yes + (yes === 'Agree' ? 'd' : '') : yes);
    }
    if (box) box.hidden = m !== 'feedback';
    const w = words(it);
    if (also) also.hidden = !(m === 'feedback' && /^\s*agreed\b/i.test(w) && w.replace(/^\s*agreed[.,!:;\s]*/i, '').trim());
  }

  /* Send reads Sent, what is left, or Not typed when the last press typed
     nothing, its reason on hover. It spins while its line types. */
  let sending = false, gone = '';
  /* The side notes proposed that I neither took nor skipped, as 1100
     reads them. Send waits on each, as on an open item. */
  const waiting = () => NOTE.opinions.filter(o => o.open).length;
  function sendButton() {
    const button = $('send');
    if (!button) return;
    const notes = waiting();
    const left = D.items.filter(it => !answered(it)).length, lost = !D.sent && !left && !notes && gone;
    button.disabled = !!D.sent || left > 0 || notes > 0 || sending;
    button.classList.toggle('sent', !!D.sent);
    button.classList.toggle('gone', !!lost);
    button.classList.toggle('busy', sending);
    button.title = lost || '';
    label(button, D.sent ? 'Sent' : left ? 'Send · ' + left + ' left'
      : notes ? 'Send · side note left' : lost ? NOT_TYPED : 'Send');
  }

  /* Every keystroke is the answer. It is posted half a second after the
     last one, and at once when I leave the box or press Send. Each save
     waits for the one before, so they land in the order I typed them. */
  let pending = null, timer = 0, saving = Promise.resolve();
  function typed(it) {
    if (D.sent) return;
    pending = it;
    paint(it);
    status(it, 'Saving…');
    clearTimeout(timer);
    timer = setTimeout(flush, 500);
  }
  /* A save that never landed says so, and is tried again with the next
     keystroke or the next flush. Words that landed wait no more. */
  function flush() {
    clearTimeout(timer);
    if (!pending) return saving;
    const it = pending, t = boxOf(it.n), text = t ? t.value : '';
    pending = null;
    return saving = saving.then(() => live.post(it === NOTE ? {act: 'note', text} : {act: 'feedback', n: it.n, text})).then(got => {
      if (got.ok) {
        if (t && t.value === text) live.sent(t);
        return status(it);
      }
      if (!pending) pending = it;
      status(it, got.ok === false ? 'Not saved: ' + got.said : 'Not saved: 1100 did not answer. It saves again as you type.');
    });
  }
  /* The next open item, else my side note: with all answered, every move
     on lands there. */
  function next(n) {
    const open = D.items.filter(it => !answered(it)).map(it => it.n);
    return open.find(k => Number(k) > Number(n)) || open[0] || 'note';
  }
  /* An Agree, pressed: it shows at once, and is 1100's once 1100 draws it.
     Refused, it goes back, and the page says why. */
  function agreeTo(it, on) {
    agreeing[it.n] = on;
    paint(it);
    saving = saving.then(() => live.post({act: 'agree', n: it.n, on})).then(got => {
      if (got.ok) return;
      delete agreeing[it.n];
      delete choosing[it.n];
      paint(it);
      live.said(got.said);
    });
  }
  /* One side of an item's switch, pressed. Agree hides its box, keeping
     its words for a change of mind, clears its feedback and moves on to the
     next open item, or my side note. Feedback clears its agree, opens its
     box with the words an Agree hid, and puts my cursor there. */
  function choose(it, k) {
    if (!it || it === NOTE || D.sent) return;
    const t = boxOf(it.n);
    if (k === 'agree') {
      if (locked(it)) return;
      if (t && t.value) { kept[it.n] = t.value; t.value = ''; t.dispatchEvent(new Event('input', {bubbles: true})); flush(); }
      choosing[it.n] = 'agree';
      if (!agreed(it)) agreeTo(it, 'yes');
      paint(it);
      const n = next(it.n);
      if (n !== it.n) go(n, n === 'note');
      return;
    }
    choosing[it.n] = 'feedback';
    if (agreed(it) && !locked(it)) agreeTo(it, '');
    if (t && !t.value && kept[it.n]) { t.value = kept[it.n]; t.dispatchEvent(new Event('input', {bubbles: true})); }
    delete kept[it.n];
    paint(it);
    if (t) { t.focus({preventScroll: true}); fit(t); }
  }
  /* Take it presses Agree, or writes one session's words as my feedback,
     still mine to edit. Either moves on, as Agree does. A note
     taken is added under my side note's words, and stays there. */
  function takeIt(n, by) {
    const it = own(n), t = it && boxOf(it.n);
    const p = it && (it.opinions || []).find(o => o.by === by);
    if (!p || D.sent) return;
    if (p.v === 'agree') return choose(it, 'agree');
    if (!t) return;
    if (it !== NOTE) { choosing[it.n] = 'feedback'; paint(it); }
    const mine = t.value.trimEnd();
    t.value = it === NOTE && mine ? (mine.includes(p.words.trim()) ? mine : mine + '\n' + p.words) : p.words;
    t.dispatchEvent(new Event('input', {bubbles: true}));
    flush();
    if (it === NOTE) { fit(t); t.focus({preventScroll: true}); }
    else go(next(it.n));
  }
  /* Send waits for the last keystroke to land, then for the page to stand
     as the wave's file does, so the session reads what I see. Only a line
     that typed reads Sent. Anything else says why. */
  function send() {
    if (D.sent || sending || !D.items.every(answered)) return;
    if (waiting()) return go('note', false);
    sending = true;
    gone = '';
    live.said('');
    sendButton();
    flush().then(() => live.now()).then(() => live.post({act: 'send', worn: D.key})).then(got => {
      sending = false;
      if (got.ok) D.sent = 'yes';
      else live.said(gone = got.said);
      stand();
    });
  }

  /* The page, brought in line with the answers as they stand: each item's
     colours, its box and its line, then the tools. A sent wave takes no
     typing, so my cursor leaves its box: left there, live.js would keep
     its words over the next wave's. */
  function stand() {
    const a = document.activeElement;
    if (D.sent && a && a.closest && a.closest('.fbx')) a.blur();
    shut();
    for (const it of [...D.items, NOTE]) {
      const t = boxOf(it.n);
      if (t) { if (!PHONE && !t.placeholder.endsWith(HINT)) t.placeholder = t.placeholder.replace(/\.$/, '') + HINT; fit(t); }
      paint(it);
      status(it, pending && pending.n === it.n ? 'Saving…' : '');
    }
    sendButton();
    room();
  }
  /* 1100's answers, read again. An Agree it now draws is its own. */
  function read() {
    const was = D.wave;
    try { D = JSON.parse($('wave').textContent); } catch (e) {}
    if (D.wave !== was) opened = false;
    NOTE.opinions = D.notes || [];
    for (const n of Object.keys(agreeing)) { const it = find(n); if (!it || it.agree === agreeing[n]) delete agreeing[n]; }
    /* A switch 1100 now draws is its own. Feedback pressed with no words yet stays mine. */
    for (const n of Object.keys(choosing)) {
      const it = find(n);
      if (!it || (choosing[n] === 'agree' ? it.agree === 'yes' && !it.feedback : !!it.feedback)) delete choosing[n];
    }
  }

  document.addEventListener('click', e => {
    // An item's Copy: its lines in the wave file, through the shell's copied().
    const cp = e.target.closest('#items .item > .cp');
    if (cp) return copied(cp);
    const to = e.target.closest('[data-go], #index .tab[data-k], [data-take], [data-skip], [data-choose], #send');
    if (!to) return;
    // Skip: one proposed side note, left out. 1100 draws it skipped.
    if ('skip' in to.dataset) { if (!D.sent) live.post({act: 'skip', by: to.dataset.skip}); }
    else if ('choose' in to.dataset) choose(find(to.dataset.n), to.dataset.choose);
    else if (to.id === 'send') send();
    else if ('take' in to.dataset) takeIt(to.dataset.take, to.dataset.by);
    else { const k = to.dataset.go || to.dataset.k; go(k, k === 'note'); }
  });
  document.addEventListener('input', e => {
    const t = e.target.closest('.fbx textarea'), it = t && own(t.dataset.n);
    // Words typed are feedback: the switch turns to it.
    if (it && it !== NOTE && t.value) choosing[it.n] = 'feedback';
    if (it) { typed(it); fit(t); }
  });
  /* On my Mac, Return in a box moves on, as Agree does, the cursor in the
     next open box. In my side note, with all answered, it sends. Shift+Return
     makes a new line. My phone's Return makes a new line. */
  document.addEventListener('keydown', e => {
    const t = e.target.closest('.fbx textarea'), it = t && own(t.dataset.n);
    if (!it || PHONE || e.isComposing || e.key !== 'Enter' || e.shiftKey || e.altKey || e.ctrlKey || e.metaKey) return;
    e.preventDefault();
    const n = next(it.n);
    if (n === it.n && D.items.every(answered)) send();
    else go(n, true);
  });
  document.addEventListener('focusin', e => {
    const t = e.target.closest('.fbx textarea');
    if (t) { typing = t.dataset.n; fit(t); outline(); }
  });
  document.addEventListener('focusout', e => {
    const t = e.target.closest('.fbx textarea');
    if (!t) return;
    if (typing === t.dataset.n) typing = null;
    fit(t);
    flush();
    outline();
  });
  /* Home's zoom reflows the page under the same scrollTop, and the scroll it
     causes would move the item at the top. So, after the reflow, each chart
     fits again, and the item I was reading comes back as far into it as I was,
     still the one Agree and my typing go to. */
  addEventListener('ws-zoom', () => {
    const n = cur, into = part;
    requestAnimationFrame(() => {
      fitAll();
      reflow();
      const el = $('t-' + n);
      if (el) main().scrollTop = placeOf(el) + into * el.offsetHeight;
      cur = n;
      part = into;
      outline();
    });
  });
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
  function land(k, settled) {
    if (!innerWidth) { owed = [k, settled]; return; }
    owed = null;
    go(k);
    if (settled) charts().then(() => { if (cur === k && !typing) go(k); });
  }
  addEventListener('hashchange', () => shown(decodeURIComponent(location.hash.slice(1))));
  addEventListener('message', e => {
    if (e.source === parent && e.data && e.data.ws && typeof e.data.place === 'string') shown(e.data.place.replace(/^#/, ''));
  });
  addEventListener('beforeunload', flush);

  live.ready(() => {
    read();
    if (!$('wave')) return;
    stand();
    /* On my Mac, a letter or a paste anywhere on the page lands in the box of
       the item at the top, with no click, its switch turned to Feedback.
       Home hands it one landing on home itself, through typeIn. */
    anywhere(text => {
      const it = own(at()), t = it && boxOf(it.n);
      if (!t || t.disabled || D.sent) return false;
      if (it !== NOTE && mode(it) !== 'feedback') choose(it, 'feedback');
      t.focus();
      t.setRangeText(text, t.value.length, t.value.length, 'end');
      t.dispatchEvent(new Event('input', {bubbles: true}));
      return true;
    });
    main().addEventListener('scroll', spy, {passive: true});
    /* Main's own size is watched, so each box and the room after the last
       item follow the glass, home's rail and home's zoom alike, and a
       landing owed lands. */
    new ResizeObserver(() => { reflow(); if (owed && innerWidth) land(...owed); }).observe(main());
    const want = decodeURIComponent(location.hash.slice(1));
    const landed = find(want) ? want : (D.items.find(it => !answered(it)) || D.items[0] || {}).n || '';
    if (landed) land(landed, true);
    else charts();
  });
  /* 1100 changed the page: its answers are read again, and the page stands
     by them. An item gone from under me hands over to the first one open. */
  live.drawn(() => {
    read();
    stand();
    if (D.items.length && !own(cur)) go((D.items.find(it => !answered(it)) || D.items[0]).n);
    else outline();
    charts();
  });
})();
