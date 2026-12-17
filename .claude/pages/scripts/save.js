/* save.js — a page's downloads, saved through iOS's Share sheet in my iPhone's home-screen app. */
(() => {
  "use strict";
  if (!window.homeApp || !navigator.share) return;
  const kept = new Map();
  async function shared(save) {
    const ready = kept.get(save.href);
    if (ready) {
      if (save.dataset.was) {
        save.innerHTML = save.dataset.was;
        delete save.dataset.was;
      }
      try {
        await navigator.share({ files: [ready] });
      } catch (_e) {}
      return;
    }
    if (save.dataset.busy) return;
    save.dataset.busy = "1";
    save.style.opacity = ".5";
    try {
      const r = await fetch(save.href);
      if (!r.ok) throw new Error(r.status);
      const blob = await r.blob();
      const file = new File([blob], save.getAttribute("download"), {
        type: blob.type || "application/octet-stream",
      });
      kept.set(save.href, file);
      try {
        await navigator.share({ files: [file] });
      } catch (e) {
        if (e.name !== "NotAllowedError") return;
        save.dataset.was = save.innerHTML;
        save.textContent = "Save";
        save.style.textDecoration = "none";
      }
    } catch (_e) {
    } finally {
      delete save.dataset.busy;
      save.style.opacity = "";
    }
  }
  document.addEventListener("click", (e) => {
    const save = e.target.closest("a[download]");
    if (save) {
      e.preventDefault();
      shared(save);
    }
  });
})();
