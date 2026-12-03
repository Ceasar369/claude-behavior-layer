/* teams.js — the Teams tab's own script, teams-page.py's.

   The switch shows the chart horizontal or vertical, as the clarify page's
   does. A press on a wait tag lights up the mission it waits on; again, it
   puts it out. A press on a mission opens it over the right half; Close,
   or the same mission again, shuts it. In it, a press on a fold's heading
   opens or shuts it, and a press on an objective opens or shuts its proof.
   The direction, what is lit, what is open, each fold and each objective
   are mine, not 1100's, so a redraw keeps them. The direction stays on
   this browser. */
(() => {
  const KEPT = 'teams-dir';
  const FLIP = {tb: ['lr', '↔ Horizontal'], lr: ['tb', '↕ Vertical']};
  let dir = localStorage.getItem(KEPT) === 'tb' ? 'tb' : 'lr', lit = '', open = '';
  // Each fold and objective I pressed, by its mission and its own key: open or shut.
  const set = new Map();
  const key = el => el.closest('.tpane').dataset.k + '|' + (el.dataset.f || 'g' + el.dataset.g);
  const fold = (h, on) => {
    h.setAttribute('aria-expanded', on);
    h.nextElementSibling.classList.toggle('open', on);
  };
  const goal = (r, on) => {
    r.setAttribute('aria-expanded', on);
    r.nextElementSibling.hidden = !on;
  };
  const show = () => {
    const chart = document.querySelector('.tchart');
    if (!chart) return;
    chart.classList.toggle('lr', dir === 'lr');
    chart.classList.toggle('tb', dir === 'tb');
    const flip = document.querySelector('.chart-strip .flip');
    if (flip) flip.textContent = FLIP[dir][1];
    if (!document.querySelector(`.tpane[data-k="${CSS.escape(open)}"]`)) open = '';
    for (const c of document.querySelectorAll('.mcard')) {
      c.classList.toggle('lit', c.dataset.k === lit);
      c.classList.toggle('on', c.dataset.k === open);
    }
    for (const t of document.querySelectorAll('.wt')) t.classList.toggle('on', t.dataset.on === lit);
    for (const p of document.querySelectorAll('.tpane')) p.classList.toggle('on', p.dataset.k === open);
    for (const h of document.querySelectorAll('.tpane h2.fold')) if (set.has(key(h))) fold(h, set.get(key(h)));
    for (const r of document.querySelectorAll('.tpane tr.og')) if (set.has(key(r))) goal(r, set.get(key(r)));
  };
  // A press on a fold's heading or an objective: it flips, and stays so.
  const flipped = el => {
    const on = el.getAttribute('aria-expanded') !== 'true';
    set.set(key(el), on);
    (el.matches('h2.fold') ? fold : goal)(el, on);
  };
  live.ready(() => {
    show();
    live.drawn(show);
    document.addEventListener('keydown', e => {
      const el = (e.key === 'Enter' || e.key === ' ') && e.target.closest('.tpane h2.fold, .tpane tr.og');
      if (el) { e.preventDefault(); flipped(el); }
    });
    document.addEventListener('click', e => {
      if (e.target.closest('.chart-strip .flip')) {
        dir = FLIP[dir][0];
        localStorage.setItem(KEPT, dir);
        return show();
      }
      const tag = e.target.closest('.wt');
      if (tag) {
        lit = lit === tag.dataset.on ? '' : tag.dataset.on;
        show();
        const to = lit && document.querySelector(`.mcard[data-k="${CSS.escape(lit)}"]`);
        if (to) to.scrollIntoView({block: 'nearest'});
        return;
      }
      if (e.target.closest('.tpane .close')) { open = ''; return show(); }
      const press = e.target.closest('.tpane h2.fold, .tpane tr.og');
      if (press) return flipped(press);
      const wave = e.target.closest('.wavego');
      if (wave) {
        if (parent !== window) parent.postMessage({ws: 1, open: 'clarify', nn: wave.dataset.nn}, '*');
        else location.href = '/p/clarify/' + wave.dataset.nn;
        return;
      }
      const card = e.target.closest('.mcard');
      if (card) { open = open === card.dataset.k ? '' : card.dataset.k; show(); }
    });
  });
})();
