/* system.js — System's own script, on the contract. */
(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const data = () => {
    try {
      return JSON.parse($("system").textContent);
    } catch {
      return { zooms: [1] };
    }
  };

  /* Each port's link opens at the address System itself was opened at, as home's links do. */
  function linked() {
    document.querySelectorAll("a[data-port]").forEach((a) => {
      a.href = `${location.protocol}//${location.hostname}:${a.dataset.port}/`;
    });
  }

  /* The rail's own zoom, on this device, kept as rail-zoom, which home hears change. */
  function zoom() {
    const z = +localStorage.getItem("rail-zoom");
    return data().zooms.includes(z) ? z : 1;
  }
  function paint() {
    const tools = $("rail");
    if (!tools) return;
    const z = zoom(),
      zooms = data().zooms;
    tools.querySelector(".pct").textContent = Math.round(z * 100) + "%";
    tools.querySelector('[data-z="-1"]').disabled = z === zooms[0];
    tools.querySelector('[data-z="1"]').disabled =
      z === zooms[zooms.length - 1];
  }

  /* How long since each Healthchecks.io check's last ping, ticked here, so 1100 draws nothing that ticks. */
  const ago = (t) => {
    const d = Math.max(0, Math.floor(Date.now() / 1000 - t));
    return d < 60
      ? "just now"
      : d < 3600
        ? Math.floor(d / 60) + " min ago"
        : Math.floor(d / 3600) + " h ago";
  };
  const tick = () =>
    document.querySelectorAll("[data-since]").forEach((e) => {
      e.textContent = ago(+e.dataset.since);
    });

  function drawn() {
    linked();
    paint();
    tick();
    repick();
  }

  /* One setting saved: it posts to /, as before the contract. Refused, its
     sentence shows along the foot. Done, the page is brought in line at once. */
  async function save(body, box) {
    const got = await live.post(body, "/");
    if (got.ok) {
      if (box) live.sent(box);
      live.now();
    } else live.said(got.said);
    return got;
  }

  /* A finding's button: End asks once more first, its buttons giving way
     to its question. The guard's answer shows under its line. */
  const flip = (row) =>
    row.querySelectorAll(":scope > .bs, :scope > .q").forEach((e) => {
      e.hidden = !e.hidden;
    });
  async function guard(b, row) {
    if (b.dataset.verb === "end" && !("sure" in b.dataset)) return flip(row);
    if ("back" in b.dataset) return flip(row);
    const all = row.querySelectorAll("button"),
      sure = "sure" in b.dataset;
    for (const s of row.querySelectorAll(".said")) s.remove();
    all.forEach((x) => {
      x.disabled = true;
    });
    const got = await live.post({
      act: b.dataset.verb,
      finding: row.dataset.id,
    });
    all.forEach((x) => {
      x.disabled = false;
    });
    if (sure) flip(row);
    if (got.said) {
      row.insertAdjacentHTML("beforeend", '<span class="said"></span>');
      row.lastChild.textContent = got.said;
    }
  }

  /* A chart value pressed: its model and effort pickers open under its line,
     or close when open. Only one picker is open. */
  function pick(b) {
    const was = b.closest(".ln").querySelector(".pick");
    shut();
    if (was && was.dataset.part === b.dataset.part) return;
    unfold(b);
  }
  function shut() {
    for (const p of document.querySelectorAll("#chart .pick")) p.remove();
    document.querySelectorAll("#chart .val.open").forEach((v) => {
      v.classList.remove("open");
      v.setAttribute("aria-expanded", "false");
    });
  }
  /* The open picker, drawn again from its value as 1100 now draws it, so
     each pill pairs with the value saved, never the one it opened on. */
  function repick() {
    const p = document.querySelector("#chart .pick");
    if (!p) return;
    const b = [...document.querySelectorAll("#chart .val")].find(
      (v) =>
        v.dataset.work === p.dataset.work && v.dataset.part === p.dataset.part,
    );
    shut();
    if (b) unfold(b);
  }
  /* A value's picker, under its line. A backup's greys what would stand
     above its row: the model first, then the effort. */
  function unfold(b) {
    const ln = b.closest(".ln");
    const d = data(),
      r = d.ranks,
      [tm, te] = b.dataset.top.split(" ");
    const rank = (m, e) =>
      r.models.indexOf(m) * 10 + r.efforts.indexOf(e || "medium");
    const backup = b.dataset.part === "backup",
      m = b.dataset.model,
      e = b.dataset.effort;
    const above = (mm, ee) => backup && rank(mm, ee) > rank(tm, te);
    const pills = (items) => {
      const s = document.createElement("span");
      s.className = "pills";
      s.dataset.k = "chart-set";
      s.append(...items);
      return s;
    };
    const pill = (label, shade, on, off, set) => {
      const x = document.createElement("button");
      x.type = "button";
      x.textContent = label;
      x.style.setProperty("--g", shade);
      if (on) x.classList.add("on");
      x.disabled = off;
      x.dataset.model = set[0];
      x.dataset.effort = set[1];
      return x;
    };
    const efforts = e ? d.efforts : [...d.efforts, ["", "#1f857a"]];
    const box = document.createElement("div");
    box.className = "pick";
    box.dataset.work = b.dataset.work;
    box.dataset.part = b.dataset.part;
    box.append(
      pills(
        d.models.map(([f, , shade]) =>
          pill(
            f[0].toUpperCase() + f.slice(1),
            shade,
            f === m,
            backup && r.models.indexOf(f) > r.models.indexOf(tm),
            [f, above(f, e) ? te : e],
          ),
        ),
      ),
      pills(
        efforts.map(([v, shade]) =>
          pill(
            v === "medium" ? "med" : v || "default",
            shade,
            v === e,
            above(m, v),
            [m, v],
          ),
        ),
      ),
    );
    ln.appendChild(box);
    b.classList.add("open");
    b.setAttribute("aria-expanded", "true");
  }

  const FORMS = {
    limit: ["threshold", "threshold"],
  };
  const valid = (id, v) => /^\d{1,2}$/.test(v.trim()) && +v > 0;

  live.ready(() => {
    drawn();
    live.drawn(drawn);
    setInterval(tick, 30000);
    addEventListener("storage", (e) => {
      if (e.key === "rail-zoom") paint();
    });

    document.addEventListener("input", (e) => {
      const box = e.target;
      if (box.matches && box.matches("#threshold"))
        box.classList.toggle("bad", !valid(box.id, box.value));
    });
    document.addEventListener("submit", (e) => {
      const form = e.target,
        [id, name] = FORMS[form.id] || [];
      if (!id) return;
      e.preventDefault();
      const box = $(id);
      if (!valid(id, box.value)) return;
      save({ [name]: box.value.trim() }, box);
    });
    document.addEventListener("click", (e) => {
      const b = e.target.closest("button");
      if (!b || b.disabled) return;
      const row = b.closest("#mem .row");
      if (row) return guard(b, row);
      if (b.matches(".mbar")) {
        const to = $(b.dataset.to);
        if (to) to.scrollIntoView();
        return;
      }
      if (b.matches("#rail [data-z]")) {
        const zooms = data().zooms;
        localStorage.setItem(
          "rail-zoom",
          zooms[
            Math.max(
              0,
              Math.min(zooms.length - 1, zooms.indexOf(zoom()) + +b.dataset.z),
            )
          ],
        );
        return paint();
      }
      const group = b.parentNode.dataset.k;
      if (b.matches("#effort button, #model button"))
        return save({ [group]: b.dataset.v });
      /* My account rule: a press sets its model and effort's account, and one on the filled account clears it. */
      if (group === "rule") {
        const of = b.parentNode.dataset;
        return save({
          rule: of.family,
          rule_effort: of.effort,
          rule_account: b.classList.contains("on") ? "" : b.dataset.v,
        });
      }
      /* A ban: a press bans its model on that account, or lifts the ban. */
      if (group === "ban") {
        return save({
          ban: b.parentNode.dataset.family,
          ban_account: b.dataset.v,
          ban_on: b.classList.contains("on") ? "0" : "1",
        });
      }
      if (group === "chart") return pick(b);
      /* A picker's pill: the picker waits greyed until the page shows its save. */
      if (group === "chart-set") {
        const p = b.closest(".pick");
        p.querySelectorAll("button").forEach((x) => {
          x.disabled = true;
        });
        return save({
          chart: p.dataset.work,
          chart_part: p.dataset.part,
          chart_model: b.dataset.model,
          chart_effort: b.dataset.effort,
        }).then(repick);
      }
    });
  });
})();
