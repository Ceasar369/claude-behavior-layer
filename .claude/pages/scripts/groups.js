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
  // What I hold until Move: the session picked, every waiting move, and the line the last Move left: done, or
  // its refusal, kept past the redraw its own groups' change brings.
  // A move's `to` is "" when it takes its sessions out to no group. Its `tell` is its switch, Silent until I press Tell.
  let picked = "",
    moves = [],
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
  // The group holding a session, by its head, or "". One thing alone in its group, a session or a whole team,
  // has no other to leave.
  const holder = (n) =>
    Object.keys(D.groups).find((g) => D.groups[g].includes(n)) || "";
  const moveOf = (n, to) => {
    const team = teamOf(n),
      who = team ? D.teams[team] : [n],
      at = holder(who[0]);
    const from = at && D.groups[at].length > who.length ? at : "";
    return { who, team, from, to };
  };
  // The sessions of group G: a session standing alone is the group it would start.
  const inside = (g) => D.groups[g] || [g];
  // A session of group G that stays there: a move names it, so a head moved away takes no newcomer along.
  const stays = (g, pick) =>
    inside(g).find((n) => !waitsOn(n) && !pick?.who.includes(n)) || "";
  const fits = (m, g) => !!m && !inside(g).includes(m.who[0]) && !!stays(g, m);
  const pickedName = () => (teamOf(picked) ? `team ${teamOf(picked)}` : picked);
  const named = (m) =>
    m.team
      ? `team ${m.team} (sessions ${and(m.who)})`
      : isAdvisor(m.who[0])
        ? `advisor ${m.who[0]}`
        : `session ${m.who[0]}`;
  const waitsOn = (n) => moves.find((m) => m.who.includes(n));
  const where = (m) => (m.to ? `to ${esc(m.to)}` : "out");

  const chip = (n) =>
    `<span class="sq" style="background-color:var(--${esc(D.sessions[n].colour)})">${esc(n)}</span>`;
  const role = (n) =>
    (D.roles[n] || [])
      .map((r) =>
        r === "advisor"
          ? `<span class="role" title="Advisor">${ICON.advisor}</span>`
          : `<span class="role" title="Driver">${ICON.plan}</span>`,
      )
      .join("");
  const takeOut = (n, label) =>
    `<button type="button" class="x" data-out="${esc(n)}" aria-label="Take out ${esc(label)}">Take out</button>`;
  const isPicked = (n) => !!picked && moveOf(picked, "").who.includes(n);

  // A session alone in a group carries its own Take out; a team's sits on its title.
  function row(n) {
    const waits = waitsOn(n);
    const button =
      `<button type="button" class="row${waits ? " waits" : ""}" data-pick="${esc(n)}" aria-pressed="${isPicked(n)}">` +
      `${chip(n)}<span class="nm">${esc(D.sessions[n].name)}</span>` +
      (waits ? `<span class="to">${where(waits)}</span>` : "") +
      role(n) +
      "</button>";
    const beside =
      moveOf(n, "").from && !teamOf(n) && !waits
        ? takeOut(n, n)
        : picked && !holder(n) && fits(moveOf(picked, ""), n)
          ? `<button type="button" class="add" data-add="${esc(n)}">+ Group with ${esc(pickedName())}</button>`
          : "";
    return beside ? `<div class="line">${button}${beside}</div>` : button;
  }

  function team(t) {
    const waits = waitsOn(t);
    return (
      `<div class="tm"><div class="tt">${ICON.plan} Team ${esc(t)}` +
      (waits
        ? `<span class="to">${where(waits)}</span>`
        : moveOf(t, "").from
          ? takeOut(t, `team ${t}`)
          : "") +
      `</div>${D.teams[t].map(row).join("")}</div>`
    );
  }

  // A card holds one group of the rail. Its title is its advisor, else its first session alone; a team
  // by itself wears its own title. The titled session is picked and taken out there. Under it, why the group
  // stands; a session alone that another waits to join has its card already.
  function card(g) {
    const teams = [...new Set(inside(g).map(teamOf).filter(Boolean))],
      alone = inside(g).filter((n) => !teamOf(n)),
      a = alone.find(isAdvisor) || alone[0] || "",
      waits = a && waitsOn(a);
    const pick = picked ? moveOf(picked, "") : null,
      ok = fits(pick, g);
    const joining = moves.filter((m) => m.to === g).flatMap((m) => m.who);
    const word = ok ? `Add ${pickedName()} to ${a || `team ${g}`}` : "Add";
    const head = a
      ? `<div class="hd"><button type="button" class="pick" data-pick="${esc(a)}" aria-pressed="${isPicked(a)}">` +
        `${chip(a)}<span class="nm">${esc(D.sessions[a].name)}</span>${role(a)}</button>` +
        (waits
          ? `<span class="to">${where(waits)}</span>`
          : moveOf(a, "").from
            ? takeOut(a, a)
            : "") +
        `</div><div class="dim">${esc(D.why[g] || "Grouped by you")}</div>`
      : "";
    return (
      `<section class="card">${head}<div class="in">` +
      alone
        .filter((n) => n !== a)
        .map(row)
        .join("") +
      teams.map(team).join("") +
      joining
        .map(
          (n) =>
            `<div class="row ghost">${chip(n)}<span class="nm">${esc(D.sessions[n].name)}</span><span class="to">joining</span></div>`,
        )
        .join("") +
      `<button type="button" class="add" data-add="${esc(g)}"${ok ? "" : " disabled"}>+ ${esc(word)}</button></div></section>`
    );
  }

  // One switch a move: Silent tells nobody, Tell types one line into each session the move touches.
  function told(m, i) {
    const side = (tell, word) =>
      `<button type="button" role="radio" data-tell="${tell ? 1 : ""}" data-i="${i}" aria-checked="${!!m.tell === tell}">${word}</button>`;
    return `<div class="switch" role="radiogroup" aria-label="Who is told of ${esc(named(m))}">${side(false, "Silent")}${side(true, "Tell")}</div>`;
  }

  function waiting() {
    if (!moves.length) return "";
    const lines = moves
      .map(
        (m, i) =>
          `<div class="what"><b>${esc(cap(named(m)))}</b>${m.from ? ` from ${chip(m.from)}` : ""} to ${m.to ? chip(m.to) : "no group"}` +
          told(m, i) +
          `<button type="button" class="x" data-remove="${i}">Remove ${esc(m.team ? `team ${m.team}` : m.who[0])}</button></div>`,
      )
      .join("");
    return (
      `<section class="move" aria-label="Waiting moves"><div class="list">${lines}</div>` +
      '<div class="btns"><button type="button" class="btn send" id="move">Move</button>' +
      '<button type="button" class="btn" id="cancel">Cancel all</button></div></section>'
    );
  }

  function draw() {
    const started = new Set(
      moves.map((m) => m.to).filter((n) => n && !D.groups[n]),
    );
    const alone = Object.keys(D.sessions)
      .filter((n) => !holder(n) && !started.has(n))
      .sort();
    const leaving = moves.filter((m) => !m.to).flatMap((m) => m.who);
    // In the rail's order: each group at the place of its lowest number.
    const top = [...Object.keys(D.groups), ...started].sort((x, y) =>
      inside(x)[0].localeCompare(inside(y)[0]),
    );
    $("gp").innerHTML =
      waiting() +
      (receipt
        ? `<p class="done" role="status">${ICON.check}<span>${esc(receipt)}</span></p>`
        : "") +
      (trouble ? `<p class="bad" role="alert">${esc(trouble)}</p>` : "") +
      (top.length
        ? `<h2>Groups</h2><div class="grid">${top.map(card).join("")}</div>`
        : '<div class="empty"><p>No group stands.</p></div>') +
      (alone.length || leaving.length
        ? `<h2>In no group</h2><div class="pool">${alone.map(row).join("")}` +
          leaving
            .map(
              (n) =>
                `<div class="row ghost">${chip(n)}<span class="nm">${esc(D.sessions[n].name)}</span><span class="to">leaving</span></div>`,
            )
            .join("") +
          "</div>"
        : "");
  }

  // Each Add or Take out waits with the rest. A session moved again replaces its earlier move. One moving away
  // ends the group it was about to start.
  function place(m) {
    if (m.to ? !fits(m, m.to) : !m.from) return;
    const rest = moves.filter(
      (x) =>
        !x.who.some((n) => m.who.includes(n)) &&
        (D.groups[x.to] || !m.who.includes(x.to)),
    );
    moves = [...rest, m];
    picked = "";
    receipt = "";
    trouble = "";
    draw();
  }

  async function land(b) {
    // Typing takes seconds, and 1100 redraws meanwhile: what was sent is kept here, as read() drops what landed.
    const sent = moves,
      names = cap(and(sent.map(named)));
    const all = sent.map((m) => ({
      who: m.who,
      to: m.to && (stays(m.to) || m.to),
      tell: !!m.tell,
    }));
    const got = await live.pressed(
      b,
      { act: "send", moves: JSON.stringify(all) },
      { word: "Moved", not: "Not moved" },
    );
    if (!got.ok) {
      trouble = got.said;
      draw();
      return;
    }
    trouble = "";
    receipt = `${names} moved. ${got.said || (sent.some((m) => m.tell) ? "Each session a Tell move touches was told." : "Nobody was told.")}`;
    moves = moves.filter(
      (m) => !sent.some((s) => s.who[0] === m.who[0] && s.to === m.to),
    );
    draw();
  }

  document.addEventListener("click", (e) => {
    const t = e.target.closest?.("button");
    if (!t || t.disabled || !$("gp").contains(t)) return;
    if (t.dataset.pick) {
      const n = t.dataset.pick;
      picked = isPicked(n) ? "" : n;
      receipt = "";
      draw();
    } else if (t.dataset.add) place(moveOf(picked, t.dataset.add));
    else if (t.dataset.out) place(moveOf(t.dataset.out, ""));
    else if (t.dataset.i) {
      moves[Number(t.dataset.i)].tell = !!t.dataset.tell;
      draw();
    } else if (t.dataset.remove) {
      moves.splice(Number(t.dataset.remove), 1);
      draw();
    } else if (t.id === "cancel") {
      moves = [];
      draw();
    } else if (t.id === "move") land(t);
  });

  // 1100 put new data in place: the groups are drawn again, what I hold kept. A move whose session left the
  // rail, or whose group no longer stands, leaves; so does one already landed. A session alone that joined a
  // group meanwhile starts none.
  function read() {
    given = $("data").textContent;
    D = JSON.parse(given);
    moves = moves
      .filter((m) => m.who.every((n) => D.sessions[n]))
      .map((m) => ({ ...moveOf(m.who[0], m.to), tell: m.tell }))
      .filter((m) =>
        m.to
          ? (D.groups[m.to] || (D.sessions[m.to] && !holder(m.to))) &&
            !inside(m.to).includes(m.who[0])
          : m.from,
      );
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
