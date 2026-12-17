/* Tests — tick elapsed times and lay out each run on one clock. */
(() => {
  "use strict";
  const all = (selector, root = document) => [
    ...root.querySelectorAll(selector),
  ];
  const number = (el, key) => (key in el.dataset ? +el.dataset[key] : null);
  function set(el, words) {
    if (el.textContent !== words) el.textContent = words;
  }

  function dayLabels() {
    const today = new Date().toDateString(),
      yesterday = new Date(Date.now() - 864e5).toDateString();
    for (const el of all("[data-day]")) {
      const at = new Date(+el.dataset.day * 1000),
        day = at.toDateString();
      const date = () =>
        at.toLocaleDateString("en-GB", {
          weekday: "short",
          day: "numeric",
          month: "short",
        });
      if ("word" in el.dataset) {
        set(
          el,
          day === today
            ? "Earlier today"
            : day === yesterday
              ? "Yesterday"
              : `On ${date()}`,
        );
      } else {
        el.dataset.hm ??= el.textContent;
        set(
          el,
          (day === today
            ? ""
            : day === yesterday
              ? "yesterday "
              : `${date()} `) + el.dataset.hm,
        );
      }
    }
  }

  function label(track, start, end) {
    const words = track.querySelector(".tp-words");
    if (!words) return;
    track.classList.remove("tp-under");
    words.style.left = `calc(${end}% + 6px)`;
    words.style.right = "";
    const width = track.clientWidth,
      need = words.offsetWidth;
    if (!width || need <= width * (1 - end / 100) - 6) return;
    words.style.left = "";
    if (need <= width * (start / 100) - 6)
      words.style.right = `calc(${100 - start}% + 6px)`;
    else track.classList.add("tp-under");
  }

  function lay(time, now) {
    const began = number(time, "began"),
      going = "going" in time.dataset;
    let end = began;
    // Unstarted bars follow the previous bar or the latest end above this lane.
    const tracks = new Map();
    for (const row of all(
      ":scope > .tp-lane > summary, :scope > .tp-alone",
      time,
    )) {
      const track = row.querySelector(".tp-track"),
        above = end;
      let cursor;
      const spans = all(".tp-bar", track).map((bar) => {
        const start = number(bar, "from"),
          from = start ?? cursor ?? above;
        const estimate = start === null ? number(bar, "usual") || 0 : 0;
        const to =
          number(bar, "to") ??
          (bar.matches(".running") ? Math.max(from, now) : from + estimate);
        cursor = Math.max(to, cursor || 0);
        end = Math.max(end, to);
        return [from, to];
      });
      tracks.set(track, spans);
      const lane = row.closest(".tp-lane");
      if (lane)
        all(".tp-part .tp-track", lane).forEach((part, i) => {
          tracks.set(part, spans.slice(i, i + 1));
        });
    }
    const total = Math.max(
      60,
      end - began,
      number(time, "usual"),
      going ? now - began : 0,
    );
    const percent = (x) => ((x - began) / total) * 100;
    for (const [track, spans] of tracks) {
      const bars = all(".tp-bar", track);
      spans.forEach(([from, to], i) => {
        if (!bars[i]) return;
        bars[i].style.left = `${percent(from)}%`;
        bars[i].style.width = `${Math.max(0, percent(to) - percent(from))}%`;
      });
      if (spans.length)
        label(
          track,
          Math.min(...spans.map((s) => percent(s[0]))),
          Math.max(...spans.map((s) => percent(s[1]))),
        );
    }
    if (going) time.style.setProperty("--tp-now", `${percent(now)}%`);
    const axis = time.querySelector(".tp-axis .tp-track");
    if (!axis || axis.dataset.key === String(total)) return;
    axis.dataset.key = total;
    const step =
      [1, 2, 5, 10, 15, 30, 60].find((n) => total / 60 / n <= 8) || 120;
    const ticks = [];
    for (let m = 0; m * 60 <= total; m += step)
      ticks.push(
        `<span class="tp-tick" style="left:${((m * 60) / total) * 100}%">${m}</span>`,
      );
    axis.innerHTML = ticks.join("");
  }

  function edges(table) {
    const past = table.scrollWidth - table.clientWidth;
    table.classList.toggle("tp-more-l", past > 1 && table.scrollLeft > 1);
    table.classList.toggle(
      "tp-more-r",
      past > 1 && table.scrollLeft < past - 1,
    );
  }
  function tick() {
    dayLabels();
    all(".tp-where").forEach(edges);
    const now = Math.floor(Date.now() / 1000);
    for (const el of all("span[data-since]:not(.tp-bar)")) {
      const s = Math.max(0, now - +el.dataset.since);
      set(el, s < 90 ? `${s} s` : `${Math.round(s / 60)} min`);
    }
    for (const el of all("[data-late]")) el.hidden = now < +el.dataset.late;
    for (const time of all(".tp-time")) lay(time, now);
  }
  live.ready(() => {
    document.addEventListener(
      "scroll",
      (e) => {
        if (e.target.matches?.(".tp-where")) edges(e.target);
      },
      true,
    );
    tick();
    live.drawn(tick);
    setInterval(tick, 1000);
  });
})();
