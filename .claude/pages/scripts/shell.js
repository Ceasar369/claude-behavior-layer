/* shell.js — what every page runs first: home's zoom, the home-app check, the watch's address, my typing. */
try {
  if (parent !== window) {
    /* Framed by 1100's home, a page wears home's zoom from its first draw, so
     nothing it lays out moves once home applies it. FRAME follows it after. */
    const z = +localStorage.getItem("home-zoom");
    if (z && z !== 1) document.documentElement.style.zoom = String(z);
  }
} catch (_e) {}
/* Whether 1100 runs as my iPhone's home-screen app, asked of the top
   window: null when that window cannot be read. frame.js and save.js read
   it, each with its own answer for null. */
window.homeApp = (() => {
  try {
    return (
      top.navigator.standalone === true ||
      top.matchMedia("(display-mode: standalone)").matches
    );
  } catch (_e) {
    return null;
  }
})();
/* Where a page asks for its held watch, home's and live.js's alike: this
   Mac's other name, "" when it has none or cannot be reached. A browser
   holds six requests to one name at once, over every tab, so a watch held
   at the page's own name takes a place its files wait for: six open pages
   can take them all, and leave a tab empty. Through Tailscale there is one
   name, and no such limit. */
window.watchAt = (async () => {
  const other = { localhost: "127.0.0.1", "127.0.0.1": "localhost" }[
    location.hostname
  ];
  if (!other || !location.port) return "";
  const at = "//" + other + ":" + location.port;
  const reached = fetch(at + "/health", {
    mode: "no-cors",
    cache: "no-store",
  }).then(
    () => at,
    () => "",
  );
  // Six watches already held there, none answered yet: this one waits its turn there.
  return Promise.race([
    reached,
    new Promise((done) => setTimeout(done, 2000, at)),
  ]);
})();
/* When I last typed into a field here: a page never reloads within three
   seconds of it, so a reload never takes a box away mid-word. WATCH and
   home's watch both wait on it. */
addEventListener(
  "input",
  () => {
    window.typedAt = Date.now();
  },
  true,
);
addEventListener(
  "wheel",
  (e) => {
    if (e.ctrlKey) e.preventDefault();
  },
  { passive: false },
);
addEventListener("gesturestart", (e) => e.preventDefault());
addEventListener("gesturechange", (e) => e.preventDefault());
(() => {
  let settle = 0;
  addEventListener("resize", () => {
    clearTimeout(settle);
    settle = setTimeout(() => {
      const s = document.body.style;
      s.transform = "translateZ(0)";
      requestAnimationFrame(() =>
        requestAnimationFrame(() => {
          s.transform = "";
        }),
      );
    }, 150);
  });
})();
