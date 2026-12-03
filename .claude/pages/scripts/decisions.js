/* decisions.js — the Decisions tab folds every wave each time it shows.

   A wave opens by a click on its head, the browser's own <details>. Home
   keeps a tab's frame while another tab shows, hidden. Once the page's
   body leaves the screen, every wave folds again, so it shows folded. */
live.ready(() => {
  new IntersectionObserver(seen => {
    if (!seen[seen.length - 1].isIntersecting)
      document.querySelectorAll('details.wave[open]').forEach(d => { d.open = false; });
  }).observe(document.body);
});
