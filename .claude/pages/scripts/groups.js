/* groups.js — the Groups page's own script, on the contract: lib/live.py. */
(() => {
  const $ = (id) => document.getElementById(id);
  const esc = (s) =>
    String(s ?? "")
      .replace(/&/g, "&amp;")
      .replace(/"/g, "&quot;")
      .replace(/</g, "&lt;");
  let D = null,
    ICON = {},
    given = "";
  // What I hold until Send: the session picked, every waiting move, my edits of each advisor's message, and
  // the line the last Send left: done, or its refusal, kept past the redraw its own lists' move brings.
  let picked = "",
    moves = [],
    edits = {},
    receipt = "",
    trouble = "";

  const and = (w) =>
    w.length < 2
      ? w.join("")
      : `${w.slice(0, -1).join(", ")} and ${w[w.length - 1]}`;
  const cap = (s) => s[0].toUpperCase() + s.slice(1);
  const isAdvisor = (n) => D.advisors.includes(n);
  const teamOf = (n) =>
    Object.keys(D.teams).find((t) => D.teams[t].includes(n)) || "";
  const holder = (lists, n) =>
    Object.keys(lists).find((a) => lists[a].includes(n)) || "";
  const after = (lists, ms) => {
    const out = {};
    for (const a of Object.keys(lists)) out[a] = lists[a].slice();
    for (const m of ms) {
      for (const a of Object.keys(out))
        out[a] = out[a].filter((n) => !m.who.includes(n));
      out[m.to] = [...out[m.to], ...m.who].sort();
    }
    return out;
  };
  const moveOf = (n, to) => {
    const team = teamOf(n),
      who = team ? D.teams[team] : [n];
    return { who, team, from: holder(D.lists, who[0]), to };
  };
  // An empty advisor listed by another draws inside that one's group, not as its own.
  const folded = (lists, a) =>
    isAdvisor(a) && !lists[a].length && !!holder(lists, a);
  // Never an advisor under itself, nor under one it holds.
  const fits = (lists, m, to) => {
    if (!m || m.from === to) return false;
    for (let n = to, seen = 0; n && seen < 99; n = holder(lists, n), seen++)
      if (m.who.includes(n)) return false;
    return true;
  };
  const named = (m) =>
    m.team
      ? `team ${m.team} (sessions ${and(m.who)})`
      : isAdvisor(m.who[0])
        ? `advisor ${m.who[0]}`
        : `session ${m.who[0]}`;

  // One message per advisor: all it gains, then all it lets go of that it follows, drives or checks.
  function drafts() {
    const out = {};
    const told = (m) =>
      m.from ? m.who.filter((n) => D.tends[m.from]?.[n]) : [];
    const who = [
      ...new Set([
        ...moves.map((m) => m.to),
        ...moves.filter((m) => told(m).length).map((m) => m.from),
      ]),
    ];
    for (const a of who.sort()) {
      const gains = moves.filter((m) => m.to === a),
        losses = moves.filter((m) => m.from === a && told(m).length),
        words = [];
      if (gains.length) {
        const many = gains.length > 1 || gains[0].team;
        words.push(
          `${cap(and(gains.map(named)))} ${many ? "join" : "joins"} your group.`,
        );
        for (const n of gains.flatMap((m) => m.who))
          words.push(`Advise me on session ${n}.`);
      }
      for (const m of losses)
        words.push(
          `${cap(named(m))} ${m.team ? "leave" : "leaves"} your group, for advisor ${m.to}.`,
          ...told(m).map(
            (n) => `You no longer need to ${D.tends[m.from][n]} session ${n}.`,
          ),
        );
      out[a] = words.join(" ");
    }
    return out;
  }

  const chip = (n) =>
    `<span class="sq" style="background-color:var(--${esc(D.sessions[n].colour)})">${esc(n)}</span>`;

  function row(n) {
    const waits = moves.find((m) => m.who.includes(n));
    const on = picked && moveOf(picked, "").who.includes(n);
    return (
      `<button type="button" class="row${waits ? " waits" : ""}" data-pick="${esc(n)}" aria-pressed="${!!on}">` +
      `${chip(n)}<span class="nm">${esc(D.sessions[n].name)}</span>` +
      (waits ? `<span class="to">to ${esc(waits.to)}</span>` : "") +
      (isAdvisor(n)
        ? `<span class="role" title="Advisor">${ICON.advisor}</span>`
        : "") +
      "</button>"
    );
  }

  function box(a) {
    const pick = picked ? moveOf(picked, "") : null;
    const rest = pick
      ? moves.filter((m) => !m.who.some((n) => pick.who.includes(n)))
      : moves;
    const ok = pick && fits(after(D.lists, rest), pick, a);
    const joining = moves.filter((m) => m.to === a).flatMap((m) => m.who);
    if (folded(D.lists, a) && !ok && !joining.length) return "";
    const own = D.lists[a].filter((n) => !teamOf(n));
    const teams = [...new Set(D.lists[a].map(teamOf).filter(Boolean))];
    const word = ok
      ? `Add ${pick.team ? `team ${pick.team}` : picked} to ${a}`
      : "Add";
    return (
      `<section class="card"><div class="hd">${chip(a)}<span>${esc(D.sessions[a].name)}</span></div>` +
      `<div class="in">${own.map(row).join("")}` +
      teams
        .map(
          (t) =>
            `<div class="tm"><div class="tt">${ICON.plan} Team ${esc(t)}</div>${D.teams[t].map(row).join("")}</div>`,
        )
        .join("") +
      joining
        .map(
          (n) =>
            `<div class="row ghost">${chip(n)}<span class="nm">${esc(D.sessions[n].name)}</span><span class="to">joining</span></div>`,
        )
        .join("") +
      `<button type="button" class="add" data-add="${esc(a)}"${ok ? "" : " disabled"}>+ ${esc(word)}</button></div></section>`
    );
  }

  function waiting() {
    if (!moves.length) return "";
    const drafted = drafts(),
      to = Object.keys(drafted).sort();
    const text = (a) => (edits[a] ? edits[a].text : drafted[a]);
    const lines = moves
      .map(
        (m, i) =>
          `<div class="what"><b>${esc(cap(named(m)))}</b>${m.from ? ` from ${chip(m.from)}` : ""} to ${chip(m.to)}` +
          `<button type="button" class="x" data-remove="${i}">Remove ${esc(m.team ? `team ${m.team}` : m.who[0])}</button></div>`,
      )
      .join("");
    const boxes = to
      .map(
        (a) =>
          `<label class="msg"><span>To <b>${esc(a)} ${esc(D.sessions[a].name)}</b></span>` +
          `<textarea data-to="${esc(a)}" data-draft="no">${esc(text(a))}</textarea>` +
          (edits[a] && edits[a].drafted !== drafted[a]
            ? `<span class="stale">A move changed after your edit. <button type="button" class="x" data-redraft="${esc(a)}">Redraft</button></span>`
            : "") +
          "</label>",
      )
      .join("");
    const blank = to.some((a) => !text(a).trim());
    return (
      `<section class="move" aria-label="Waiting moves"><div class="list">${lines}</div><div class="msgs">${boxes}</div>` +
      `<div class="btns"><button type="button" class="btn send" id="send"${blank ? " disabled" : ""}>Send to ${esc(and(to))}</button>` +
      '<button type="button" class="btn" id="cancel">Cancel all</button></div></section>'
    );
  }

  function draw() {
    const listed = new Set(Object.values(D.lists).flat());
    const alone = Object.keys(D.sessions).filter(
      (n) => !listed.has(n) && !isAdvisor(n),
    );
    $("gp").innerHTML =
      waiting() +
      (receipt
        ? `<p class="done" role="status">${ICON.check}<span>${esc(receipt)}</span></p>`
        : "") +
      (trouble ? `<p class="bad" role="alert">${esc(trouble)}</p>` : "") +
      (D.advisors.length
        ? `<h2>Groups</h2><div class="grid">${D.advisors.map(box).join("")}</div>`
        : '<div class="empty"><p>No advisor runs.</p></div>') +
      (alone.length
        ? `<h2>In no group</h2><div class="pool">${alone.map(row).join("")}</div>`
        : "");
  }

  // Each Add waits with the rest. A session added again replaces its earlier move; added back where it sits,
  // it leaves the list.
  function add(to) {
    const m = moveOf(picked, to),
      rest = moves.filter((x) => !x.who.some((n) => m.who.includes(n)));
    if (!fits(after(D.lists, rest), m, to)) return;
    moves = m.from === to ? rest : [...rest, m];
    picked = "";
    receipt = "";
    trouble = "";
    draw();
  }

  async function send(b) {
    const drafted = drafts(),
      messages = {};
    for (const a of Object.keys(drafted))
      messages[a] = edits[a] ? edits[a].text : drafted[a];
    const sent = moves.map((m) => ({ who: m.who, to: m.to }));
    const got = await live.pressed(
      b,
      {
        act: "send",
        moves: JSON.stringify(sent),
        messages: JSON.stringify(messages),
      },
      { word: "Sent", not: "Not sent" },
    );
    if (!got.ok) {
      trouble = got.said;
      draw();
      return;
    }
    trouble = "";
    receipt = `${cap(and(moves.map(named)))} moved. Sent to ${and(Object.keys(messages).sort())}.`;
    moves = [];
    edits = {};
    draw();
  }

  document.addEventListener("click", (e) => {
    const t = e.target.closest?.("button");
    if (!t || t.disabled || !$("gp").contains(t)) return;
    if (t.dataset.pick) {
      const n = t.dataset.pick;
      picked = picked && moveOf(picked, "").who.includes(n) ? "" : n;
      receipt = "";
      draw();
    } else if (t.dataset.add) add(t.dataset.add);
    else if (t.dataset.remove) {
      moves.splice(Number(t.dataset.remove), 1);
      draw();
    } else if (t.dataset.redraft) {
      delete edits[t.dataset.redraft];
      draw();
    } else if (t.id === "cancel") {
      moves = [];
      edits = {};
      draw();
    } else if (t.id === "send") send(t);
  });
  document.addEventListener("input", (e) => {
    const a = e.target.dataset?.to;
    if (!a) return;
    edits[a] = { text: e.target.value, drafted: drafts()[a] };
    const s = $("send");
    if (s)
      s.disabled = [...document.querySelectorAll("#gp textarea")].some(
        (x) => !x.value.trim(),
      );
  });

  // 1100 put new data in place: the groups are drawn again, what I hold kept. A move whose session no longer
  // runs, or whose advisor no longer does, leaves.
  function read() {
    given = $("data").textContent;
    D = JSON.parse(given);
    moves = moves.filter(
      (m) => D.advisors.includes(m.to) && m.who.every((n) => D.sessions[n]),
    );
    moves = moves
      .map((m) => ({ ...m, from: holder(D.lists, m.who[0]) }))
      .filter((m) => m.from !== m.to);
    if (picked && !D.sessions[picked]) picked = "";
  }
  live.drawn(() => {
    if ($("data").textContent === given) return;
    read();
    draw();
  });
  live.ready(() => {
    ICON = JSON.parse($("icons").textContent);
    read();
    draw();
  });
})();
