/* save.js — a page's downloads, saved through iOS's Share sheet in my iPhone's home-screen app.

   1100 opened from my iPhone's home-screen icon has one window, and no
   way back: a download there replaces 1100 with the file, and a pop-up
   page saves nothing. So a press on any a[download] fetches the file, and
   hands it to iOS's Share sheet, whose Save to Files keeps it. Closing the
   sheet leaves 1100 as it was. iOS lets a press open the sheet only within
   a moment of it, and a file 1100 draws takes longer: the button then
   reads Save, and its next press opens the sheet with the file kept.
   Everywhere else the link downloads as it is. It loads before a page's own
   script, so a page reads e.defaultPrevented to know the press is taken.
   The page sits in 1100's frame, so the window asked is the top one. */
(() => {
  'use strict';
  const APP = (() => {
    try { return top.navigator.standalone === true || top.matchMedia('(display-mode: standalone)').matches; }
    catch (e) { return false; }
  })();
  if (!APP || !navigator.share) return;
  const kept = new Map();
  async function shared(save) {
    const ready = kept.get(save.href);
    if (ready) {
      if (save.dataset.was) { save.innerHTML = save.dataset.was; delete save.dataset.was; }
      try { await navigator.share({files: [ready]}); } catch (e) {}
      return;
    }
    if (save.dataset.busy) return;
    save.dataset.busy = '1';
    save.style.opacity = '.5';
    try {
      const r = await fetch(save.href);
      if (!r.ok) throw new Error(r.status);
      const blob = await r.blob();
      const file = new File([blob], save.getAttribute('download'), {type: blob.type || 'application/octet-stream'});
      kept.set(save.href, file);
      try { await navigator.share({files: [file]}); }
      catch (e) {
        if (e.name !== 'NotAllowedError') return;
        save.dataset.was = save.innerHTML;
        save.textContent = 'Save';
        save.style.textDecoration = 'none';
      }
    } catch (e) {} finally {
      delete save.dataset.busy;
      save.style.opacity = '';
    }
  }
  document.addEventListener('click', e => {
    const save = e.target.closest('a[download]');
    if (save) { e.preventDefault(); shared(save); }
  });
})();
