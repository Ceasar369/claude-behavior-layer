/* sheet.js — home lays a page of 1100's own over 1100, with Done.

   In my iPhone's home-screen app, 1100 is one window with no way back: a
   page of its own opened in a new window replaces it whole. So a page
   inside 1100 asks home instead, frame.js's {ws: 1, sheet: address}, and
   home shows that address over everything, under a bar whose Done takes
   it away and leaves 1100 as it was. Only 1100's own addresses: iOS shows
   another site in its own sheet, with its own Done. */
(() => {
  const css = document.createElement('style');
  css.textContent = `
  #sheet { position:fixed; inset:0; z-index:1000; display:flex; flex-direction:column; background:var(--bg, #0f1115); }
  #sheet .sheet-bar { flex:none; display:flex; flex-direction:row; align-items:center; min-height:44px;
    background:var(--panel, #161922); border-bottom:1px solid var(--line, #242835);
    padding:env(safe-area-inset-top, 0px) calc(4px + env(safe-area-inset-right, 0px)) 0 calc(4px + env(safe-area-inset-left, 0px)); }
  #sheet .sheet-done { flex:none; min-height:44px; min-width:72px; padding:0 14px; border:0; background:none; cursor:pointer;
    color:var(--blue, #5b8def); font:600 17px -apple-system, system-ui, sans-serif; }
  #sheet .sheet-at { flex:1; min-width:0; margin-right:72px; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;
    color:var(--dim, #8b91a3); font:13px ui-monospace, Menlo, monospace; text-align:center; }
  #sheet iframe { flex:1; width:100%; border:0; background:#fff; }`;
  document.head.appendChild(css);
  addEventListener('message', e => {
    const d = e.data || {};
    if (!d.ws || typeof d.sheet !== 'string' || e.origin !== location.origin) return;
    let to;
    try { to = new URL(d.sheet, location.href); } catch (x) { return; }
    if (to.origin !== location.origin) return;
    document.getElementById('sheet')?.remove();
    const s = document.createElement('div');
    s.id = 'sheet';
    s.innerHTML = '<div class="sheet-bar"><button class="sheet-done">Done</button><span class="sheet-at"></span></div><iframe></iframe>';
    s.querySelector('.sheet-at').textContent = to.pathname + to.search + to.hash;
    s.querySelector('iframe').src = to.href;
    s.querySelector('.sheet-done').addEventListener('click', () => s.remove());
    document.body.appendChild(s);
  });
})();
