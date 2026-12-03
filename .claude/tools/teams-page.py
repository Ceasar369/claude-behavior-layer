#!/usr/bin/env python3
"""teams-page.py — the Driver tab: one chart of every team and session a
driver drives, what each builds, how far along it is, and what waits on
what across teams.

The session holding a plan of teams wears it: the thinker preparing it,
then the driver that took it. So does any session driving another. Each
tab reads its own session's teams.json, which tools/teams.py keeps, each
team's own plan, its stages.json, and lib/successor.py's driving.json.
A team lead driving its own plan's sessions reads that plan as its own
team, every stage and mission. A session it drives with no team, and
no mission of its plan, reads as a team of one mission: the
mission file it was launched on, lib/missions.py's launched(), or my
first message there. A closed team reads its plan where its driver kept
it, reports/<its lead's title>/, every stage done.

The tab is the locked prototype teams-who-waits g6/v1, its stages and
missions the locked prototype driver-tab-stages g1/v1, looks 3 and 5:

  - one line above the chart for what its session holds for me: its open
    wave, waiting on me, which a press opens in its Clarify tab;
  - the clarify page's switch, ↕ Vertical or ↔ Horizontal: the teams one
    under another, each the whole width, or a column per team, side by side.
    One team flips its stages instead: one under another, or a column each;
  - each team's card: its seat and name, what it builds, its stage, and
    its finish lines green;
  - each stage, a band under its team's card, its missions tiles that wrap.
    A tile reads its badge and its state in words, working, ✓ done, ready
    to launch while its row waits on a launch page, or not started; then
    its name whole, on a line of its own; then its finish lines green;
  - a mission waiting on another team's carries a tag naming that mission
    whole, "waits on 50 · A2 · test corners", orange, or grey once met:
    "met · 50 · A1 · checks changes". A press on the tag lights up the
    mission it waits on. No line runs between missions;
  - a press on a mission opens it over the right half, the whole tab on
    my phone, as the locked prototype driver-side-panel g1/v1, look 1: a
    line summing its objectives' states, then its objectives folded open,
    then its mission folded shut, each under its heading: page rule 63.
    An objective is a row, its mark and state word, then its end state; a
    tap opens its command, what it expects and what it printed. The chart
    keeps the whole width.

The direction, what is lit and what is open, each fold and each
objective too, are mine, not 1100's: the tab's script keeps them across
a redraw. The tab takes no press of its own.

A team whose plan holds numbers, lib/needs.py's numbered(), draws the
locked prototype teams-needs-tree g7/v1 instead: a tile's mission by its
number, mission 05, as lib/plans.py's tag() names it, and a launched one
as its square, the mission large and its session small beneath; each
stage named by its letter and what it comes after; its finished missions
folded into one line. A team holding none draws as above.

1100 imports this file for tab: the tab shows while a session holds
teams.json or drives a session, last among its tabs, and never waits on me. A team
lead driving only its own plan's missions wears none: its Plan page shows
that plan, and one plan never shows on two pages. On the contract,
lib/live.py's, it draws through drawn, files and LIVE.
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import launch  # noqa: E402
import live  # noqa: E402
import needs  # noqa: E402
import page  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402
import successor  # noqa: E402
import waves  # noqa: E402
from missions import first_ask, launched, objectives_path, objectives_text  # noqa: E402

teams = page.tool("teams")

# A mission's state, and its colour on the card.
COLOUR = {"running": "green", "done": "grey", "ready": "blue", "not started": "grey"}
# A mission's state, in words on its tile.
WORDS = {"running": "working", "done": "✓ done", "ready": "ready to launch", "not started": "not started"}

# A finish list's line: "- [ ] words", or "- [x] words" once green.
ITEM = re.compile(r"^\s*- \[( |x|X)\] (.+)$")
# A Run line under it: its command, then what it must print.
RUN = re.compile(r"^Run:\s*`(.*)`\s*→\s*`(.*)`\s*$")
# An objective's state: its colour, its mark and its word. What waits on me wears yellow: page rule 48.
GOAL = {"red": ("red", "✗", "not proven"), "yours": ("gold", "●", "waits on you"),
        "proven": ("green", "✓", "proven"), "agreed": ("green", "✓", "you agreed")}


def kept(nn: str) -> bool:
    """Whether session NN holds a plan of teams, its thinker then its
    driver, or drives any session."""
    return os.path.isfile(teams.path(nn)) or bool(successor.taken(nn))


def mission_state(m: dict, held: dict, rows: list) -> str:
    """running while its session holds its number; done once that session
    left it; ready while its row waits on its team's launch page."""
    n = m.get("session", "")
    if n:
        rec = held.get(n)
        return "running" if rec and (not m.get("title") or rec.get("title") == m["title"]) else "done"
    for r in rows:
        if r.get("name") == m.get("name") or m.get("file") and m["file"] in r.get("message", ""):
            return "ready"
    return "not started"


def closed_plan(nn: str, seat: str) -> tuple:
    """A closed team's plan, as its driver NN kept it, and the folder it
    sits in: reports/<its lead's title>/stages.json, the newest when its
    seat led twice. ({}, "") when none is kept."""
    kept = os.path.join(registry.folder(nn), "reports")
    try:
        ids = [d for d in os.listdir(kept) if d.startswith(f"{seat}-")
               and os.path.isfile(os.path.join(kept, d, plans.PLAN))]
    except OSError:
        ids = []
    if not ids:
        return {}, ""
    at = max((os.path.join(kept, d) for d in ids), key=lambda d: os.path.getmtime(os.path.join(d, plans.PLAN)))
    try:
        with open(os.path.join(at, plans.PLAN)) as f:
            return json.load(f), at
    except (OSError, ValueError):
        return {}, ""


def moved(file: str, seat: str, ended: str) -> str:
    """A closed team's mission file, where its driver kept it."""
    lead = os.path.relpath(registry.folder(seat), registry.ROOT) + os.sep
    if not ended or not file.startswith(lead):
        return file
    return os.path.relpath(os.path.join(ended, file[len(lead):]), registry.ROOT)


def finish_of(m: dict) -> list:
    """Mission M's finish list, read once for its tile and its pane: [] with no mission file."""
    return finish_rows(objectives_text(objectives_path(m["file"], m["id"]))) if m.get("file") else []


def single(n: str, r: dict, held: dict, running) -> dict:
    """A session NN drives with no team, read as a team of one mission:
    its seat and title, what its mission builds, and its finish lines.
    Launched on no mission file, its mission is my first message there."""
    file = launched(n, held)
    rel = os.path.relpath(file, registry.ROOT) if file else ""
    text = read(rel) if rel else first_ask(n, held)
    k = os.path.basename(file).split("-")[0] if file else ""
    head = next((l[1:].strip() for l in text.splitlines() if l.startswith("# ")), "")
    name = head.split("—", 1)[-1].strip() if head else r.get("title", "").partition("-")[2]
    builds = next((l.strip() for l in text.splitlines() if l.strip() and not l.startswith("#")), "")
    builds = builds if rel else builds.split(". ")[0].rstrip(".") + "."
    m = {"id": k, "name": name, "session": n, "title": r.get("title", ""), "file": rel,
         **({} if rel else {"text": text, "where": "its first message, in its pane"})}
    m["state"] = mission_state(m, held, [])
    lines = m["lines"] = finish_of(m)
    return {"seat": n, "name": name, "builds": builds, "single": True, "running": n in running, "ready": False,
            "stages": [{"name": "Mission", "missions": [m]}], "stage": "Mission" if m["state"] != "done" else "",
            "done": m["state"] == "done",
            "finish": (sum(st == "green" for st, _, _ in lines), len(lines)) if lines else None}


def team(nn: str, t: dict, held: dict, running: set, waiting: set) -> dict:
    """Team T as driver NN's chart draws it: its plan, each mission's state
    and finish lines, its stage, and its own finish lines green."""
    live_now = t["seat"] in running
    p, ended = plans.plan(t["seat"]), ""
    if not p.get("stages") and not live_now:
        p, ended = closed_plan(nn, t["seat"])
    rows = launch.read(t["seat"])
    # A plan holding numbers names a stage by its letter and what it comes after, never by a stored word.
    numbers = needs.numbered(p)
    said = lambda i: f"Stage {needs.letter(i)} · " + ("needs nothing" if not i else f"after stage {needs.letter(i - 1)}")
    stages = [{"name": said(i) if numbers else s.get("name", ""), "missions": [
        {**m, "file": moved(m.get("file", ""), t["seat"], ended),
         "state": "done" if ended else mission_state(m, held, rows)} for m in s.get("missions", [])]}
              for i, s in enumerate(p.get("stages", []))]
    for s in stages:
        for m in s["missions"]:
            m["lines"] = finish_of(m)
    left = [f for f in p.get("finish", []) if f.get("state") != "out"]
    at = next((s["name"] for s in stages if any(m["state"] != "done" for m in s["missions"])), "")
    return {**t, "stages": stages, "running": live_now, "numbers": numbers,
            "ready": not live_now and (t["seat"] in waiting or teams.ready(t)),
            "stage": at, "done": bool(stages) and not at,
            "finish": (sum(f.get("state") == "green" for f in left), len(left)) if left else None}


def world(nn: str) -> dict:
    """Everything the tab draws, read once: each team, its plan and each
    mission's state, the waits, and its session's open wave. A team lead
    driving its own plan's sessions draws that plan as its own team, first,
    and none of those sessions alone."""
    plan = teams.load(nn) if kept(nn) else {"teams": [], "shared": [], "needs": []}
    held, running = registry.entries(), launch.live()
    waiting = {str(r.get("n", "")) for r in launch.read(nn)}
    listed = list(plan["teams"])
    seats = {t["seat"] for t in listed}
    if nn not in seats and plans.plan(nn).get("stages"):
        listed.insert(0, {"seat": nn, "name": (held.get(nn) or {}).get("title", nn).partition("-")[2] or nn})
        seats |= {n for n, (lead, _) in plans.owners(held).items() if lead == nn}
    out = [team(nn, t, held, running, waiting) for t in listed]
    out += [single(n, r, held, running) for n, r in sorted(successor.taken(nn).items()) if n not in seats]
    k, head, items = waves.open_wave(nn)
    held_for_me = (k, len(items)) if k and not head.get("sent") and items else None
    return {"nn": nn, "teams": out, "needs": {w["mission"]: w["on"] for w in plan.get("needs", [])},
            "wave": held_for_me, "session": (held.get(nn) or {}).get("session_id", "")}


# ---- the chart -------------------------------------------------------------------

def team_card(t: dict) -> str:
    e = page.esc
    colour = "green" if t["running"] else "blue" if t["ready"] else "grey"
    where = ("ready to launch" if t["ready"] else "every stage done" if t["done"]
             else "not launched" if not t["running"] else t["stage"] or "no plan yet")
    finish = (f'<span class="dim">finish lines: {t["finish"][0]} of {t["finish"][1]} green</span>'
              if t["finish"] else "")
    builds = f'<span class="dim">{e(t["builds"])}</span>' if t.get("builds") else ""
    return (f'<div class="tcard" style="--c:var(--{colour})"><span class="ct">'
            f'<span class="chip" style="--c:var(--grey)">{e(t["seat"])}</span><b>{e(t["name"])}</b></span>'
            f'{builds}<span class="tst">{e(where)}</span>{finish}</div>')


def mark(m: dict, colour: str) -> str:
    """A mission's badge on its tile and its pane. In a plan holding
    numbers, its number, mission 05, and once it runs its square: the
    mission large, its session small beneath, so the two never mix. In any
    other plan, chip_of()'s chip."""
    e = page.esc
    if "no" not in m:
        return f'<span class="chip" style="--c:var(--{colour})">{e(chip_of(m))}</span>'
    if m.get("session") and m.get("state") == "running":
        return (f'<span class="sqr" style="--c:var(--{colour})" title="session {e(m["session"])}, {e(plans.tag(m))}">'
                f'{e(plans.tag(m).rpartition(" ")[2])}<span class="m">{e(m["session"])}</span></span>')
    return f'<span class="chip" style="--c:var(--{colour})">{e(plans.tag(m))}</span>'


def wait_tag(on: str, names: dict, states: dict, tags: dict | None = None) -> str:
    e = page.esc
    seat, _, mid = on.partition("-")
    mid = (tags or {}).get(on, mid)
    met = states.get(on) == "done"
    words = f'{"met ·" if met else "waits on"} {seat} · {mid} · {names.get(on, "a mission not planned yet")}'
    return f'<button type="button" class="wt{" met" if met else ""}" data-on="{e(on)}">{e(words)}</button>'


def mission_card(seat: str, m: dict, needs: dict, names: dict, states: dict, tags: dict | None = None) -> str:
    """A mission's tile: its badge and its state in words, its name whole
    on a line of its own, its finish count, then its wait: page rule 62."""
    e = page.esc
    k = f"{seat}-{m['id']}"
    colour = COLOUR[m["state"]]
    tag = wait_tag(needs[k], names, states, tags) if k in needs else ""
    lines = m.get("lines") or []
    finish = (f'<span class="fl">finish lines: {sum(st == "green" for st, _, _ in lines)} of {len(lines)} green</span>'
              if lines else "")
    return (f'<div role="button" tabindex="0" class="card mcard{" done" if m["state"] == "done" else ""}" '
            f'data-k="{e(k)}" style="--c:var(--{colour})"><div class="hd">{mark(m, colour)}'
            f'<span class="st">{WORDS[m["state"]]}</span></div>'
            f'<span class="nm">{e(m.get("name", ""))}</span>{finish}{tag}</div>')


def numbered_bands(t: dict, card) -> str:
    """A team whose plan holds numbers, under its card: its finished
    missions folded into one line, then each stage with work left, its
    letter in bold before what it comes after."""
    done = [m for s in t["stages"] for m in s["missions"] if m["state"] == "done"]
    out = (f'<details class="tfin"><summary class="finl"><span class="ok">✓ {len(done)} finished</span></summary>'
           f'<div class="cards">{"".join(card(m) for m in done)}</div></details>') if done else ""
    for s in t["stages"]:
        left = [m for m in s["missions"] if m["state"] != "done"]
        if left:
            letter, _, after = s["name"].partition(" · ")
            out += (f'<div class="band"><span class="sname"><b>{page.esc(letter)}</b> · {page.esc(after)}</span>'
                    f'<div class="cards">{"".join(card(m) for m in left)}</div></div>')
    return out


def chart(d: dict) -> str:
    names = {f"{t['seat']}-{m['id']}": m.get("name", "") for t in d["teams"] for s in t["stages"]
             for m in s["missions"]}
    states = {f"{t['seat']}-{m['id']}": m["state"] for t in d["teams"] for s in t["stages"] for m in s["missions"]}
    # A mission another team waits on is said as its own plan names it: its id, or mission 05.
    tags = {f"{t['seat']}-{m['id']}": plans.tag(m) for t in d["teams"] for s in t["stages"] for m in s["missions"]}
    rows = ""
    for t in d["teams"]:
        bands = "".join(
            f'<div class="band"><span class="sname">{page.esc(s["name"])}</span><div class="cards">'
            + "".join(mission_card(t["seat"], m, d["needs"], names, states, tags) for m in s["missions"]) + "</div></div>"
            for s in t["stages"]) if not t.get("numbers") else numbered_bands(
                t, lambda m: mission_card(t["seat"], m, d["needs"], names, states, tags))
        rows += f'<div class="trow">{team_card(t)}{bands}</div>'
    one = len(d["teams"]) == 1
    stages = f';--stages:{max(1, len(d["teams"][0]["stages"]))}' if one else ""
    return (f'<div class="chart-strip"><button type="button" class="flip">↕ Vertical</button></div>'
            f'<div class="tchart lr{" one" if one else ""}" style="--teams:{len(d["teams"])}{stages}">{rows}</div>')


# ---- one mission opened ----------------------------------------------------------------

def finish_rows(text: str) -> list:
    """A finish list's lines, as (state, line, proof): its checkbox, its
    words, and the indented lines under it, one a line, as the file writes them."""
    out = []
    for line in text.splitlines():
        if got := ITEM.match(line):
            out.append(["green" if got.group(1).lower() == "x" else "red", got.group(2).strip(), ""])
        elif out and line.startswith((" ", "\t")) and line.strip():
            out[-1][2] = (out[-1][2] + "\n" + line.strip()).strip()
    return out


def goal_state(st: str, proof: str) -> str:
    """An objective's state: a Yours line is mine, waiting on me until marked."""
    yours = any(line.startswith("Yours:") for line in proof.splitlines())
    return ("agreed" if yours else "proven") if st == "green" else "yours" if yours else "red"


def quoted(s: str) -> str:
    """A value the file wraps in backticks, without them."""
    return s[1:-1] if len(s) > 1 and s[0] == s[-1] == "`" else s


def proof_of(proof: str) -> str:
    """What an objective opens on a tap: its command, what it expects and
    what it printed, or what is mine and what I agreed. Any other line
    keeps its words."""
    e = page.esc
    rows, run, yours, shown = [], None, None, None
    for line in proof.splitlines():
        key, _, rest = line.partition(":")
        if key == "Run":
            got = RUN.match(line)
            run = got.groups() if got else (quoted(rest.strip()), "")
        elif key == "Yours":
            yours = rest.strip()
        elif key == "Shown":
            shown = quoted(rest.strip())
        else:
            rows.append(f'<span class="pf-all">{e(line)}</span>')
    said = f"<code>{e(shown)}</code>" if shown else ""
    out = []
    if run:
        out += [f'<span class="dim">Run</span><pre class="cmd">{e(run[0])}</pre>']
        out += [f'<span class="dim">Expects</span><code>{e(run[1])}</code>'] if run[1] else []
        out += ['<span class="dim">Printed</span>' + (said or '<span class="dim">Not run yet.</span>')]
    if yours is not None:
        out += [f'<span class="dim">Yours</span><span>{e(yours)}</span>']
        out += ['<span class="dim">Agreed</span>' + (said if not run and said else '<span class="dim">Not yet.</span>')]
    if shown and not run and yours is None:
        out += [f'<span class="dim">Shown</span>{said}']
    return f'<div class="pf">{"".join(out + rows)}</div>'


def objectives(lines: list) -> tuple:
    """The objectives, as (the line summing them, their table): a row each,
    its mark and state word, then its end state. A tap on a row opens its
    proof under it: page rule 32."""
    e = page.esc
    states = [goal_state(st, proof) for st, _, proof in lines]
    count = {s: states.count(s) for s in GOAL}
    ok = count["proven"] + count["agreed"]
    sums = ([f'<span style="--c:var(--red)">✗ {count["red"]} not proven</span>'] * bool(count["red"])
            + [f'<span style="--c:var(--gold)">● {count["yours"]} waits on you</span>'] * bool(count["yours"])
            + [f'<span style="--c:var(--green)">✓ {ok} of {len(lines)} proven</span>'] * bool(ok))
    rows = ""
    for i, (s, (_, line, proof)) in enumerate(zip(states, lines)):
        cells = (f'<td class="og-st"><span class="mark" style="--c:var(--{GOAL[s][0]})">{GOAL[s][1]} {GOAL[s][2]}'
                 f'</span></td><td>{e(line)}</td></tr>')
        # A line with no proof under it has nothing to open: page rule 47.
        rows += (f'<tr class="og" data-g="{i}" role="button" tabindex="0" aria-expanded="false">{cells}'
                 f'<tr class="og-pf" data-g="{i}" hidden><td colspan="2">{proof_of(proof)}</td></tr>'
                 if proof else f"<tr>{cells}")
    return (f'<p class="og-sum">{"".join(sums)}</p>',
            f'<table><thead><tr><th>State</th><th>End state</th></tr></thead><tbody>{rows}</tbody></table>')


def fold(key: str, title: str, path: str, body: str, open_: bool) -> str:
    """A section of the pane, folded under its heading, as the Plan page
    folds a mission's: a tap opens or shuts it."""
    e = page.esc
    return (f'<h2 class="sec fold" data-f="{key}" role="button" tabindex="0" aria-expanded="{str(open_).lower()}">'
            f'<span class="car">{page.icon("right", 12)}</span>{e(title)}<span class="ob-path dim">{e(path)}</span></h2>'
            f'<div class="fb{" open" if open_ else ""}">{body}</div>')


def chip_of(m: dict) -> str:
    """A mission's chip: its session and id, 06-X9, or its session alone
    when it has no id."""
    return "-".join(p for p in (m.get("session", ""), m["id"]) if p)


def read(rel: str) -> str:
    try:
        with open(os.path.join(registry.ROOT, rel)) as f:
            return f.read()
    except OSError:
        return ""


def opened(t: dict, m: dict) -> str:
    e = page.esc
    k = f"{t['seat']}-{m['id']}"
    rel = m.get("file", "")
    mission = read(rel) if rel else m.get("text", "")
    goals = objectives_path(rel, m["id"]) if rel else ""
    lines = m.get("lines") or []
    if lines:
        sums, table = objectives(lines)
        body = sums + fold("o", "Objectives", os.path.basename(goals), table, True)
    else:
        body = '<p class="dim">No objectives yet.</p>'
    body += fold("m", "Mission", os.path.basename(rel) or m.get("where", ""),
                 f"<pre>{e(mission)}</pre>" if mission else '<p class="dim">Its mission file is not written yet.</p>',
                 False)
    return (f'<div class="tpane" data-k="{e(k)}"><div class="hd">'
            f'{mark(m, COLOUR[m["state"]])}'
            f'<b>{e(m.get("name", ""))}</b><span class="dim">{"session" if t.get("single") else "team"} {e(t["seat"])}</span>'
            f'<button type="button" class="close" aria-label="Close" title="Close">{page.icon("close", 15)}</button></div>'
            f'<div class="ob">{body}</div></div>')


# ---- the tab ---------------------------------------------------------------------

CSS = "<style>\n" + page.shared("plan.css") + page.shared("walk-list.css") + page.shared("teams.css") + "</style>"


def draw(d: dict, tail: str = "") -> str:
    nn = d["nn"]
    if not d["teams"]:
        return page.render(f"{nn}-teams", [("", page.blank("Nothing driven yet") + tail)], refresh=0)
    wave = ""
    if d["wave"]:
        k, n = d["wave"]
        wave = (f'<div class="adv"><span class="chip" style="--c:var(--red)">{page.esc(nn)}</span>'
                f'<span>This session holds {n} item{"" if n == 1 else "s"} for you.</span>'
                f'<button type="button" class="link wavego" data-nn="{page.esc(nn)}">Open wave {k}</button></div>')
    panes = "".join(opened(t, m) for t in d["teams"] for s in t["stages"] for m in s["missions"])
    body = f'<div class="tt" id="items">{wave}{chart(d)}{panes}</div>'
    # A team whose plan holds numbers adds its own rules: no other tab carries them.
    css = CSS + ("<style>\n" + page.shared("plan-numbers.css") + "</style>"
                 if any(t.get("numbers") for t in d["teams"]) else "")
    return page.render(f"{nn}-teams", [("", css + body + tail + f'<script src="{live.src("teams.js")}"></script>')],
                       refresh=0)


def tab(nn: str):
    """Session NN's tab, as (its line, its file), or None unless it holds
    teams.json or drives a session: "1 team · 2 sessions". A team lead
    holding no teams.json and driving only its own plan's missions wears
    none: its Plan page shows that plan. One it drives outside its plan
    brings the tab back, counted alone."""
    if not kept(nn):
        return None
    seats = [t["seat"] for t in teams.load(nn)["teams"]]
    if not seats and (own := plans.plan(nn).get("stages")):
        seats = [m.get("session") for s in own for m in s.get("missions", []) if m.get("session")]
        seats += [n for n, (lead, _) in plans.owners(registry.entries()).items() if lead == nn]
        s = len([k for k in successor.taken(nn) if k not in seats])
        return (f"{s} session{'' if s == 1 else 's'}", successor.path(nn)) if s else None
    n, s = len(seats), len([k for k in successor.taken(nn) if k not in seats])
    words = [f"{n} team{'' if n == 1 else 's'}"] * bool(n) + [f"{s} session{'' if s == 1 else 's'}"] * bool(s)
    return " · ".join(words), teams.path(nn) if n else successor.path(nn)


# ---- the page on the contract --------------------------------------------------

def drawn(nn: str) -> str:
    """Session NN's Teams tab, on the contract."""
    d = world(nn)
    return draw(d, live.watch(d["session"]))


def files(nn: str) -> list:
    """Every file and folder whose write can move session NN's tab: its
    folder, where teams.json, launch.json and its waves come later, its own
    plan and each team's, with its folder, launch page and missions, what it
    drives and each driven session's mission folder, and every session's
    record, which says a seat or a mission runs."""
    out = [registry.WORK, registry.folder(nn), teams.path(nn), os.path.join(registry.folder(nn), registry.WAVES),
           successor.path(nn), os.path.join(registry.folder(nn), "reports")]
    for n in successor.taken(nn):
        if file := launched(n):
            out.append(os.path.dirname(file))
    for seat in [nn] + [t["seat"] for t in teams.load(nn)["teams"]]:
        own = registry.folder(seat)
        out += [own, os.path.join(own, plans.PLAN), os.path.join(own, launch.FILE)]
        for s in plans.plan(seat).get("stages", []):
            for m in s.get("missions", []):
                if m.get("file"):
                    out.append(os.path.dirname(os.path.join(registry.ROOT, m["file"])))
    for n in registry.entries():
        out.append(os.path.join(registry.folder(n), registry.RECORD))
    return list(dict.fromkeys(out))


# The tab's contract, lib/live.py's: its address, its draw, its files. I
# drive my teams from it, so it goes with the pages I act on.
LIVE = live.Page(serve.address("teams", r"(\d{2})"), drawn, files=files, acts=True)
