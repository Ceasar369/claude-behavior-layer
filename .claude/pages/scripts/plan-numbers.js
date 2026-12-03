/* plan-numbers.js — the Plan page of a plan holding numbers: its rings.

   An opened mission rings the rail: gold around each mission it waits on,
   blue around each one it unfreezes. Each rail number carries the ids it
   waits on, data-up, as tools/plan-page.py draws them. Loaded after
   plan.js, only where a plan holds numbers. It touches the screen only
   from live.ready, live.drawn and a press. */
(() => {
  'use strict';
  const shown = window.tab;
  const ups = e => (e.dataset.up || '').split(' ').filter(Boolean);
  function ring(k) {
    const rail = [...document.querySelectorAll('nav.nums .tab[data-up]')];
    const at = rail.find(e => e.dataset.k === k);
    rail.forEach(e => {
      const up = !!at && ups(at).includes(e.dataset.k), down = !!at && ups(e).includes(k);
      e.classList.toggle('hint', up || down);
      e.style.setProperty('--h', up ? 'var(--gold)' : 'var(--blue)');
    });
  }
  window.tab = k => { shown(k); ring(String(k)); };
  const again = () => ring(decodeURIComponent(location.hash.slice(1)));
  live.ready(again);
  live.drawn(again);
})();
