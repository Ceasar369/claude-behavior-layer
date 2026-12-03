/* tests.js — Tests' own script, on the contract.

   1100 draws every test, tools/tests-page.py's drawn(), and live.js puts
   each change in place. Each instant comes as its epoch. Each second, this
   script writes how long each running thing has run, in each span
   data-since, and lays each bar of the open run on one clock. A bar starts
   at its data-from and ends at its data-to; one running ends now; one not
   started follows the bar before it in its row, or, first in its row,
   the last end above it, and lasts its data-usual. An opened lane's part
   rows take their lane's places. A row of one bar, .tp-alone, is laid as
   a lane is. A running bar's ▲, data-late, shows once now is past it. The
   clock spans the run's start to its
   last end, or to its usual time when longer. A bar's words sit after it,
   before it, or under it, whichever holds them whole. A table wider than
   its tab shades each side that hides more, as it scrolls (page rule 68).
   It touches the screen only from live.ready, live.drawn and a scroll. */
(() => {
  'use strict';
  const human = s => (s < 90 ? `${s} s` : `${Math.round(s / 60)} min`);
  const set = (e, t) => { if (e && e.textContent !== t) e.textContent = t; };
  const num = (e, k) => (e.dataset[k] === undefined ? null : +e.dataset[k]);

  // Each bar's start and end, as epochs: [from, to].
  function spans(bars, after, now) {
    let cursor = null;
    return bars.map(b => {
      const usual = num(b, 'usual') || 0;
      let from = num(b, 'from');
      if (from === null) from = cursor !== null ? cursor : after;
      let to = num(b, 'to');
      if (to === null) to = b.classList.contains('running') ? Math.max(from, now) : from + (num(b, 'from') === null ? usual : 0);
      cursor = Math.max(to, cursor || 0);
      return [from, to];
    });
  }

  function place(track, laid, began, total) {
    const at = x => ((x - began) / total) * 100;
    [...track.querySelectorAll('.tp-bar')].forEach((b, i) => {
      const [from, to] = laid[i];
      b.style.left = `${at(from)}%`;
      b.style.width = `${Math.max(0, at(to) - at(from))}%`;
    });
    // Its words sit after its bars, else before them, else under them,
    // whole: never past the clock's edge, nor over the row's name.
    const words = track.querySelector('.tp-words');
    if (words && laid.length) {
      const start = Math.min(...laid.map(l => l[0])), end = Math.max(...laid.map(l => l[1]));
      track.classList.remove('tp-under');
      words.style.left = `calc(${at(end)}% + 6px)`;
      words.style.right = '';
      const width = track.clientWidth, need = words.offsetWidth;
      if (width && need > width * (1 - at(end) / 100) - 6) {
        words.style.left = '';
        if (need <= width * (at(start) / 100) - 6) words.style.right = `calc(${100 - at(start)}% + 6px)`;
        else track.classList.add('tp-under');
      }
    }
  }

  function lay(time, now) {
    const began = num(time, 'began'), going = time.dataset.going !== undefined;
    const rows = [...time.querySelectorAll(':scope > .tp-lane > summary, :scope > .tp-alone')];
    let above = began;
    const laid = rows.map(row => {
      const track = row.querySelector('.tp-track');
      const got = spans([...track.querySelectorAll('.tp-bar')], above, now);
      above = Math.max(above, ...got.map(g => g[1]));
      return [row, track, got];
    });
    const total = Math.max(60, above - began, num(time, 'usual') || 0, going ? now - began : 0);
    laid.forEach(([row, track, got]) => {
      place(track, got, began, total);
      const lane = row.closest('.tp-lane');
      if (lane && row.tagName === 'SUMMARY') {
        lane.querySelectorAll('.tp-part .tp-track').forEach((t, i) => place(t, got[i] ? [got[i]] : [], began, total));
      }
    });
    // The now line, while the run goes.
    time.querySelectorAll('.tp-track').forEach(t => {
      if (t.closest('.tp-axis')) return;
      let line = t.querySelector('.tp-now');
      if (!going) { if (line) line.remove(); return; }
      if (!line) { line = document.createElement('span'); line.className = 'tp-now'; t.prepend(line); }
      line.style.left = `${((now - began) / total) * 100}%`;
    });
    // The minutes along the bottom: at most eight marks.
    const axis = time.querySelector('.tp-axis .tp-track');
    const minutes = total / 60, step = [1, 2, 5, 10, 15, 30, 60].find(s => minutes / s <= 8) || 120;
    const marks = [];
    for (let m = 0; m * 60 <= total; m += step) marks.push(m);
    const key = marks.join(',') + '|' + total;
    if (axis && axis.dataset.key !== key) {
      axis.dataset.key = key;
      axis.innerHTML = marks.map(m => `<span class="tp-tick" style="left:${(m * 60 / total) * 100}%">${m}</span>`).join('');
    }
  }

  // A table wider than its tab: a shade on each side that hides more (page rule 68).
  function edges(table) {
    const past = table.scrollWidth - table.clientWidth;
    table.classList.toggle('tp-more-l', past > 1 && table.scrollLeft > 1);
    table.classList.toggle('tp-more-r', past > 1 && table.scrollLeft < past - 1);
  }

  // A time's day, said before it when it is not today's: yesterday, or its
  // date. Earlier today's head reads Earlier today, Yesterday, or On its date.
  const date = d => d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' });
  function days() {
    const today = new Date(), yesterday = new Date(Date.now() - 864e5);
    const same = (a, b) => a.toDateString() === b.toDateString();
    document.querySelectorAll('[data-day]').forEach(e => {
      const at = new Date(+e.dataset.day * 1000);
      if (e.dataset.word !== undefined) {
        set(e, same(at, today) ? 'Earlier today' : same(at, yesterday) ? 'Yesterday' : `On ${date(at)}`);
        return;
      }
      if (e.dataset.hm === undefined) e.dataset.hm = e.textContent;
      set(e, (same(at, today) ? '' : same(at, yesterday) ? 'yesterday ' : `${date(at)} `) + e.dataset.hm);
    });
  }

  function tick() {
    days();
    document.querySelectorAll('.tp-where').forEach(edges);
    const now = Math.floor(Date.now() / 1000);
    document.querySelectorAll('[data-since]').forEach(e => {
      if (e.tagName === 'SPAN' && !e.classList.contains('tp-bar')) set(e, human(Math.max(0, now - +e.dataset.since)));
    });
    document.querySelectorAll('[data-late]').forEach(e => { e.hidden = now < +e.dataset.late; });
    document.querySelectorAll('.tp-time').forEach(t => lay(t, now));
  }

  live.ready(() => {
    document.addEventListener('scroll', e => {
      if (e.target.classList && e.target.classList.contains('tp-where')) edges(e.target);
    }, true);
    tick();
    live.drawn(tick);
    setInterval(tick, 1000);
  });
})();
