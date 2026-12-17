/* decisions.js — the Decisions tab folds every wave each time it shows. */
live.ready(() => {
  new IntersectionObserver((seen) => {
    if (!seen[seen.length - 1].isIntersecting)
      document.querySelectorAll("details.wave[open]").forEach((d) => {
        d.open = false;
      });
  }).observe(document.body);
});
