#!/usr/bin/env python3
"""launch.py — a launch page's rows, each opened as a pane and started, the one way for page and flags alike."""

import fcntl
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import traceback
import uuid

import accounts
import advising
import ais
import chart as models_chart
import follow as follows
import hear
import iterm
import mcp
import panes
import plans
import ports
import prototype_asked
import prototypes
import registry
import ties
import typist

# Every launched session holds this file in its folder: the model and
# effort its launch named, {"model": ..., "effort": ...}, or {} when it
# named neither. Its launch writes it once the session claims its number.
# A take-over carries it into the seat, so a successor's replaces its
# seat's. lib/handover.py hands a successor what its seat was named.
NAMED = "named.json"


def default() -> dict:
    """The model and effort set on System now, which an unset session row takes as its pane opens."""
    return {"model": accounts.model(), "effort": accounts.effort()}


def named_of(number: str) -> dict | None:
    """The model and effort session NUMBER's launch named, or None when its folder holds no NAMED file."""
    try:
        with open(os.path.join(registry.folder(number), NAMED)) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return None
    got = got if isinstance(got, dict) else {}
    return {k: got[k] for k in ("model", "effort") if isinstance(got.get(k), str) and got[k]}

# The first number a session takes when none is named: 01 is my advisor's seat, 02 my behaviour lead's.
FIRST_FREE = 3

# The works that draw a prototype: another company's AI's, then Claude's own.
DRAWING = ("A prototype round", "A prototype session")
# What opens a mission's first message, told()'s or its driver's: it prototypes in its own seat.
MISSION = re.compile(r"^(?:/3-thinker )?Read your mission\b")

# A claim's rename lands within seconds. One not landed after this many was
# lost on the way, and is typed again.
RENAME = 10

# Seconds after typing that a row's shell has had to start Claude, and how
# many more times its boot line is typed when it has not. Eight rows of one
# launch each started Claude within 3 seconds of their shell.
STARTED = 10
RETYPES = 2

# A page's steps, so a failed row explains itself. The file sits beside its
# launch.json, and tools/launch-page.py deletes both once no row is left. A
# row carries its file's path as "log". A row with none, as a one-pane launch
# from tools/launch.py, logs nothing: that launch prints its own failure.
LOG = "launch-log.jsonl"

# The row each pane's refused writes belong to, while its launch runs.
WATCHED: dict = {}


def note(row: dict, pane: str, step: str, answer="") -> None:
    """Write one step to the row's log, never stopping a launch when it cannot."""
    if not row.get("log"):
        return
    try:
        with open(row["log"], "a") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "n": row.get("n", ""),
                                "pane": pane, "step": step, "answer": answer}) + "\n")
    except OSError:
        pass


def refused(pane: str, why: str) -> None:
    """A write iTerm refused, in the log of the row its pane belongs to."""
    if pane in WATCHED:
        note(WATCHED[pane], pane, "iTerm refused a write", why)


panes.MISSED[0] = refused


def browser(row: dict) -> bool:
    return row.get("kind") == "browser"


def outside(row: dict) -> str:
    """The company behind a row another company's AI runs, or "" for Claude's and a browser's."""
    co = "" if browser(row) else ais.company(row)
    return "" if co == "claude" else co


def mission_file(row: dict) -> str:
    """The mission file a row's first message names, as told() writes it, or ""."""
    m = re.search(r"\.claude/state/sessions/\d{2}/missions/[\w-]+\.md", str(row.get("message", "")))
    return m.group() if m and row.get("mission") else ""


def codes(row: dict) -> bool:
    """Whether a mission's file has its session code: its reads then end on /5-coder, as team-mission writes them."""
    try:
        with open(os.path.join(panes.ROOT, mission_file(row)), encoding="utf-8") as f:
            return "/5-coder" in f.read()
    except OSError:
        return False


def outside_wrong(row: dict) -> str:
    """Why an outside AI's row cannot launch, or ""."""
    co, word = outside(row), str(row["ai"])
    for k, what in (("drive", "drives nothing"), ("clone", "clones no session")):
        if row.get(k):
            return f"{ais.COMPANIES[co]} {what}."
    # Codex builds in its own copy, which a Claude session reviews: protocol-an-outside-ai.md, "When it builds".
    if co != "codex" and row.get("mission") and codes(row):
        return f"{ais.COMPANIES[co]} codes nothing, and mission {row['mission']} runs /5-coder. Claude takes it."
    if word != co and word not in ais.words(co):
        return f"{word} is not on this Mac. Pick one of {', '.join(ais.words(co))}."
    offered = ais.offers(co)
    model = str(row.get("model") or offered["model"])
    efforts = next((e for m, _, e in offered["models"] if m == model), None)
    if row.get("model") and efforts is None:
        return f"{ais.COMPANIES[co]} offers no model {model}. Pick one of {', '.join(m for m, *_ in offered['models'])}."
    if row.get("effort") and row["effort"] not in (efforts or []):
        return f"{model} takes no effort {row['effort']}."
    room = ais.left()
    takes = word if word != co else ais.roomiest(co, room)
    if not takes or room.get(takes, (1, 0))[0] <= 0:
        back = room.get(takes, (0, 0))[1]
        when = time.strftime(" It is back %A %-d at %H:%M.", time.localtime(back)) if back else ""
        return f"{takes or ais.COMPANIES[co]} has nothing left this week.{when}"
    return ""


def browser_number(nn: str, name: str) -> int:
    """K, when a pane's name is NN-browser-K. Otherwise 0."""
    m = re.fullmatch(rf"{nn}-browser-(\d+)", name or "")
    return int(m.group(1)) if m else 0


def browsers_named(nn: str, tree=None) -> list:
    """Every K already open as a pane named NN-browser-K, from iTerm's layout `tree` when given."""
    found = set()

    def walk(n):
        if "split" in n:
            for c in n["children"]:
                walk(c)
        elif k := browser_number(nn, n.get("name")):
            found.add(k)

    for w in iterm.tree() if tree is None else tree:
        for t in w["tabs"]:
            walk(t["root"])
    return sorted(found)


def own_page(row: dict) -> bool:
    """Whether a browser row shows one of this layer's own pages, which names itself by its title."""
    return 1000 <= ports.plain(ports.of(address(row))) <= 1999


def browser_name(nn: str, taken=(), opened=None) -> str:
    """The next NN-browser-K, past every one open, or `opened`, and every one in `taken`."""
    used = set(browsers_named(nn) if opened is None else opened) | set(taken)
    k = next(k for k in range(1, 1000) if k not in used)
    return f"{nn}-browser-{k}"


def address(row: dict) -> str:
    """A browser row's site, as an address. A bare port is a page on this machine."""
    site = str(row.get("site", "")).strip()
    if site.isdigit():
        return f"http://localhost:{site}"
    return site if "://" in site else f"http://{site}"


def live() -> set:
    running = registry.claude_records()
    return {k for k, v in registry.entries().items() if registry.pid_of(v, running)}


def teams(held: dict) -> set:
    """Every ten a team lead leads, by its digit: "1" while 10 holds a plan."""
    return {n[0] for n in held if n[1] == "0" and plans.plan(n).get("stages")}


def team_work(seat: str, name: str) -> bool:
    """Whether a launch named `name` is team lead `seat`'s team work: a plan's mission, or its helper."""
    words = registry.kebab(name)
    missions = [m for s in plans.plan(seat).get("stages", []) for m in s.get("missions", [])]
    return bool(words) and any(words == registry.kebab(m.get("name", ""))
                               or words.startswith(f"{registry.kebab(m.get('id', ''))}-helper")
                               for m in missions)


def driver(n: str) -> bool:
    """Whether session N is my driver now: its drive's record names a thinker, and no "chain"."""
    import drive  # it loads page, which loads this module, so only a pick loads it
    d = drive.record(str(n)) if re.fullmatch(r"\d{2}", str(n)) else {}
    return bool(d.get("thinker")) and not d.get("chain")


def lead_of(row: dict) -> str:
    """The lead whose plan a launch row works for, its mission, a mission's helper or its writer, or ""."""
    name, said = str(row.get("name", "")), str(row.get("message", ""))
    if registry.kebab(name).endswith(plans.WRITER):
        got = re.search(r"/team-mission (\d{2})\b", said)
        return got[1] if got else ""
    return next((nn for nn in dict.fromkeys(re.findall(r"\.claude/state/sessions/(\d{2})/", said))
                 if team_work(nn, name)), "")


def drawer(row: dict) -> bool:
    """Whether a launch row opens a prototype's drawer: its work says so, or, naming none, its message hands it the recipe."""
    work, said = row.get("work"), str(row.get("message") or "").strip()
    if row.get("mission") or MISSION.match(said) or re.match(r"[a-z0-9]+-helper\b", registry.kebab(str(row.get("name") or ""))):
        return False
    return work in DRAWING if work else os.path.basename(prototype_asked.RECIPE) in said


def draws(row: dict) -> bool:
    """Whether a launch row opens a drawer for its launcher; a locked look's builder shares a drawer's work, never its recipe."""
    return drawer(row) and os.path.basename(prototype_asked.RECIPE) in str(row.get("message") or "")


def free(taken=(), by: str = "", name: str = "", draws: bool = False) -> list:
    """The numbers a launch by session `by`, named `name`, may take, in order, as running-locally.md rules; one that DRAWS sits outside every team."""
    held, taken, running = registry.entries(), set(taken), registry.claude_records()
    led = teams(held)
    ten = str(by)[:1] if re.fullmatch(r"\d{2}", str(by)) else ""
    if ten in led and not draws and team_work(f"{ten}0", name):
        own = own_seat(f"{ten}0", name)
        pool = [own] * bool(own) + [f"{ten}{i}" for i in range(1, 10) if f"{ten}{i}" != own]
    else:
        pool = [n for n in (f"{i:02d}" for i in range(FIRST_FREE, 100)) if n[0] not in led]
        if draws:
            # A stopped session's copy of my code may still stand under its number: a drawer makes its own.
            pool = [n for n in pool if not os.path.exists(ais.build_copy(n))]
        elif ten in led and registry.kebab(name).endswith(plans.WRITER):
            pass  # it writes while the team's nine seats build
        elif ten in led:
            pool = [f"{ten}{i}" for i in range(1, 10)] + pool
        elif driver(by):
            pool = [n for n in pool if n > by] + [n for n in pool if n < by]
    return [n for n in pool if n not in taken and registry.free(n, held, running)]


def own_seat(lead: str, name: str) -> str:
    """The seat team lead LEAD's mission named `name` matches, its ten plus its number, or empty."""
    words = registry.kebab(name)
    for s in plans.plan(lead).get("stages", []):
        for m in s.get("missions", []):
            if not words or words != registry.kebab(m.get("name", "")):
                continue
            was = str((m.get("again") or {}).get("n", ""))
            if re.fullmatch(rf"{lead[0]}[1-9]", was):
                return was
            got = re.fullmatch(r"[A-Za-z]+([1-9])", str(m.get("id", "")))
            if got:
                return f"{lead[0]}{got[1]}"
    return ""


def named(row: dict) -> str:
    """The words a session row boots under, a mission's opening with its id."""
    words, k, n = row.get("name", ""), str(row.get("mission") or ""), str(row.get("n", ""))
    if k and (re.fullmatch(r"[A-Z]{2}", k) or re.fullmatch(r"\d[1-9]", n)):
        return f"{k} {words}"
    return words


def seat() -> str:
    """The seat a new team lead takes: the zero of the lowest ten no session holds, or empty."""
    held, running = registry.entries(), registry.claude_records()
    return next((f"{d}0" for d in range(1, 10)
                 if all(registry.free(f"{d}{i}", held, running) for i in range(10))), "")


def problems(rows: list) -> list:
    """What stops a launch, one line per row at fault."""
    held = live()
    seen, out = set(), []
    for i, r in enumerate(rows, 1):
        if browser(r):
            site = str(r.get("site", "")).strip()
            if not site or " " in site or (site.isdigit() and not 1 <= int(site) <= 65535):
                out.append(f"Row {i}: a site is a port, or an address.")
            continue
        n = str(r.get("n", ""))
        if not (n.isdigit() and len(n) == 2 and 1 <= int(n) <= 99):
            out.append(f"Row {i}: a number is 01 to 99.")
        elif n in held:
            out.append(f"Row {i}: {n} is held by a live session.")
        elif (by := registry.planned(n)) and str(r.get("message", "")).strip() != f"/team-drive take {by}":
            # A team's plan waits in its own seat: its team alone launches there.
            out.append(f"Row {i}: {n}'s folder holds its team's plan, for session {by}'s row of teams alone.")
        elif not registry.planned(n) and registry.files(n):
            out.append(f"Row {i}: {n}'s folder holds a stopped session's work.")
        elif n in seen:
            out.append(f"Row {i}: {n} is on another row too.")
        elif outside(r):
            if why := outside_wrong(r):
                out.append(f"Row {i}: {why}")
            elif taken := prototypes.held(str(r.get("message", "")), n, lead_of(r)):
                out.append(f"Row {i}: {prototypes.held_refusal(*taken[0], n)}")
        elif r.get("clone") and not cloned(str(r["clone"])):
            out.append(f"Row {i}: {refuse_clone(str(r['clone']))}")
        elif r.get("account") and str(r["account"]) not in panes.CONFIG:
            out.append(f"Row {i}: account {r['account']} is not on this Mac's list. "
                       f"Pick one of {', '.join(sorted(panes.CONFIG))}.")
        elif r.get("chrome") and not chrome_server(r):
            out.append(f"Row {i}: no server in {mcp.CHROME} serves Chrome profile {r['chrome']}.")
        # An account left unnamed is taken at launch, so a stand-in checks the rest.
        elif not line({**r, "account": r.get("account") or accounts.FALLBACK}):
            out.append(f"Row {i}: its account, model or effort is refused.")
        elif r.get("work") and (off := charted(r)):
            out.append(f"Row {i}: {off}")
        elif gone := [f"its {k}, {r[k]}," for k in RELATIONS if r.get(k) and str(r[k]) not in held]:
            out.append(f"Row {i}: {' and '.join(gone)} no longer runs. Pick a running session, or no one.")
        elif why := ban_refusal(r):
            out.append(f"Row {i}: {why}")
        elif taken := prototypes.held(str(r.get("message", "")), n, lead_of(r)):
            out.append(f"Row {i}: {prototypes.held_refusal(*taken[0], n)}")
        seen.add(n)
    return out


# A successor taking its seat, as lib/handover.py's message() opens: it keeps its own model.
TAKES_SEAT = re.compile(r"^First, run the skill `0-session` with exactly `\d{2} keep`")
NO_ROW = ("Refused: name its row of System's chart, which `launch.py chart` prints: --work \"<its work, whole>\". "
          "Or, when my words set its model, --mine \"<my words, quoted from my message>\".")


def chart() -> dict:
    """Each row of System's chart, lib/chart.py's, by its work."""
    return models_chart.rows()


class Banned(Exception):
    """A launch whose model and backup are both banned where they would run."""


def weighed(row: dict, account: str) -> dict:
    """ROW's chart backup when its model is banned on ACCOUNT, {} when not, or Banned with none."""
    import models
    model = str(row.get("model") or default()["model"])
    if not accounts.banned(model, account):
        return {}
    name = models.family(model) or model
    got = chart().get(str(row.get("work") or ""))
    if not got:
        raise Banned(f"{name} is banned on account {account}, and this launch names no chart row, "
                     "so it has no backup. Lift the ban on System, or launch another model.")
    b = got["backup"]
    effort = b["effort"] or str(row.get("effort") or "")
    then = str(row.get("account") or accounts.ruled(b["model"], effort or "medium") or account)
    said = f"{b['model']} {b['effort'] or 'default'}"
    if accounts.banned(b["model"], then):
        raise Banned(f"{name} is banned on account {account}, and its backup, {said}, "
                     f"is banned on account {then}. Lift a ban on System.")
    return {"model": b["model"], "effort": effort, "account": then,
            "said": f"{name} is banned on account {account}, so its backup, {said}, runs on account {then}"}


def ban_refusal(row: dict) -> str:
    """Why a session row's bans refuse it before its pane opens, or ""."""
    # An account the order would give is weighed only at its start, once taken.
    if keeps_own(row):
        return ""
    now = default()
    account = row.get("account") or accounts.ruled(row.get("model") or now["model"], row.get("effort") or now["effort"])
    try:
        weighed(row, account) if account else None
    except Banned as e:
        return f"Refused: {e}"
    return ""


def swap(row: dict, account: str) -> str:
    """The account ROW launches on, its weighed() backup taken and said when its model is banned."""
    got = {} if keeps_own(row) else weighed(row, account)
    if not got:
        return account
    gave(row, got["said"])
    row["model"], row["effort"] = got["model"], got["effort"]
    return got["account"]


def keeps_own(row: dict) -> bool:
    """Whether a session row keeps its own model, naming no row: a clone, or a successor taking its seat."""
    return bool(row.get("clone")) or bool(TAKES_SEAT.match(str(row.get("message") or "")))


# The works of System's chart that run no test of their own: a launch of one never waits on the test line.
TESTLESS = {"Thinking with me", "Advising me", "A second opinion", "A prototype session", "Walking my app",
            "Clicking in my Chrome", "Writing missions", "Leading a team", "Driving teams", "A lookup"}
# A first message opening a session I think with, a team's lead, or its driver.
THINKS = re.compile(r"\bDone when: I agree\b|\A\W*(?:run (?:the skill )?\W*)?"
                    r"(?:1-team|3-thinker|4-prototype|team-drive take|thinker-[a-z-]+)\b", re.I)


def builds(row: dict) -> bool:
    """Whether a row starts a new builder, which waits while the test line is full."""
    message = str(row.get("message") or "")
    return bool(message) and not (browser(row) or keeps_own(row) or row.get("for") in ("me", "test")
                                  or row.get("work") in TESTLESS or THINKS.search(message))


def take_row(row: dict) -> None:
    """A row naming its work takes the model and effort its row sets, where it named none."""
    got = chart().get(str(row.get("work") or ""))
    for k in ("model", "effort") if got else ():
        if got[k] and not row.get(k):
            row[k] = got[k]


def charted(row: dict) -> str:
    """Why a row naming its work leaves its chart row, or "" when it follows it."""
    import models
    rows = chart()
    got = rows.get(str(row.get("work") or ""))
    if not got:
        return (f"no row of System's chart reads \"{row.get('work')}\". "
                f"Name one whole: {'; '.join(rows)}.")
    model = str(row.get("model") or "")
    if got["model"] not in (model.lower(), models.family(model)):
        return f"its row launches {got['model']}, not {model or 'the model on System'}."
    if got["effort"] and str(row.get("effort") or "") != got["effort"]:
        return f"its row launches at {got['effort']}, not {row.get('effort') or 'the effort on System'}."
    return ""


def stage(row: dict, plan: dict | None = None) -> str:
    """The stage mission ROW sits in, in PLAN, else its id's letter, else empty."""
    k = str(row.get("mission") or "")
    for i, s in enumerate((plan or {}).get("stages") or []):
        if k and any(m.get("id") == k for m in s.get("missions") or []):
            return plans.stage(plan, i)
    m = re.fullmatch(r"([A-Za-z]+)\d+", k)
    return m[1].upper() if m else ""


def going(rows: list, ready=(), seats: int = 9) -> list:
    """The rows a launch takes: the `ready` missions' up to `seats`, and every row naming none."""
    if not any(r.get("mission") for r in rows):
        return rows
    ready = list(ready)
    mine = sorted((r for r in rows if r.get("mission") in ready), key=lambda r: ready.index(r["mission"]))
    taken = {id(r) for r in mine[:max(0, seats)]}
    return [r for r in rows if not r.get("mission") or id(r) in taken]


def told(file: str, with_me: bool = False) -> str:
    """A mission row's first message: read its mission file whole, then do it, or think it through WITH_ME."""
    # Opening on /3-thinker, it launches as any session I work with: lib/ties.py's for_me(), and builds() here.
    return (f"/3-thinker Read your mission file whole, {file}, then think it through with me." if with_me else
            f"Read your mission file whole, {file}, then do what it says.")


def staged(rows: list, plan: dict) -> list:
    """A launch page's rows once PLAN is on it: one per mission not launched yet, what I set kept."""
    waiting = [m for s in plan.get("stages", []) for m in s.get("missions", []) if not m.get("session")]
    by_name = {registry.kebab(m.get("name", "")): m for m in waiting}
    out, seen = [], set()
    for r in rows:
        m = by_name.get(registry.kebab(r.get("name", ""))) if not browser(r) else None
        if r.get("mission") and not m and r.get("status") != "booting":
            continue
        if m and m["id"] not in seen:
            old = str(r.get("mission") or "")
            if old and old != m["id"]:
                if r.get("message") == told(m["file"].replace(f"/{m['id']}-", f"/{old}-"), plans.with_me(m)):
                    r["message"] = told(m["file"], plans.with_me(m))
            r["mission"] = m["id"]
            if not r.get("account") and (m.get("again") or {}).get("account"):
                r["account"] = m["again"]["account"]
            seen.add(m["id"])
        out.append(r)
    for m in waiting:
        if m["id"] in seen:
            continue
        row = {"mission": m["id"], "name": m["name"], "message": told(m["file"], plans.with_me(m))}
        row.update({k: m[k] for k in ("ai", "model", "effort") if m.get(k)})
        if (m.get("again") or {}).get("account"):
            row["account"] = m["again"]["account"]
        out.append(row)
    return out


def renumber(launching: list, free) -> None:
    """Each launching mission row takes the first seat `free` gives it, in row order; none free, it keeps its own."""
    took = {str(o.get("n")) for o in launching if not browser(o) and not o.get("mission")}
    for r in launching:
        if browser(r) or not r.get("mission"):
            continue
        n = str(r.get("n", ""))
        new = next((m for m in free(r) if m not in took), "")
        if new and new != n:
            r["n"] = new
            d = re.search(r"[1-9]$", str(r["mission"]))
            own = f"{new[0]}{d[0]}" if d else ""
            if new == own:
                gave(r, f"{n or 'no number'} gave way to its own seat, so it runs as {new}")
            else:
                gave(r, f"its own seat {own or 'none'} is held, so it runs as {new}")
        took.add(str(r.get("n", "")))


def line(row: dict) -> str:
    """A session row's boot line, empty when its clone has nothing to fork."""
    if outside(row):
        first = os.path.relpath(os.path.join(registry.folder(row["n"]), registry.FIRST), panes.ROOT)
        return (f"{panes.UNSET}cd {panes.ROOT} && python3 .claude/tools/outside-ai.py open {row['ai']} --seat {row['n']}"
                + (f" --model {row['model']}" if row.get("model") else "")
                + (f" --effort {row['effort']}" if row.get("effort") else "") + f' "$(<{first})"')
    now = default()
    fork = ""
    if row.get("clone"):
        fork = cloned(str(row["clone"])).get("session_id", "")
        if not fork:
            return ""
    return panes.boot_line(named(row), row.get("account", ""), row.get("model") or now["model"],
                           row.get("effort") or now["effort"], row.get("n", ""), fork, chrome_server(row))


def chrome_server(row: dict) -> str:
    """The one Chrome server a row's profile names, as the JSON --mcp-config takes, or empty."""
    # A JSON string, not a file: it needs no file to outlive the launch, and the shell quotes it whole.
    profile = str(row.get("chrome") or "")
    server = mcp.chrome().get(mcp.name(profile)) if profile else None
    return json.dumps({"mcpServers": {mcp.name(profile): server}}, separators=(",", ":")) if server else ""


def cloned(nn: str) -> dict:
    """What a row cloning session NN forks from, its record's session_id, account and transcript, or {}."""
    if not str(nn).isdigit():
        return {}
    try:
        with open(os.path.join(registry.folder(nn), registry.RECORD)) as f:
            rec = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(rec, dict) or not rec.get("session_id"):
        return {}
    return {k: str(rec.get(k) or "") for k in ("session_id", "account", "transcript")}


def refuse_clone(nn: str) -> str:
    """The one sentence a clone nothing can fork from is refused with."""
    return f"Session {nn} has no conversation to clone."


def carry(target: dict, acct: str, folders: dict | None = None) -> str:
    """Copy a clone's transcript into account ACCT's projects folder, so --resume finds it; returns its path, or ""."""
    src = target.get("transcript", "")
    folders = folders or {a: v["folder"] for a, v in accounts.ACCOUNTS.items()}
    if not (src and os.path.isfile(src)):
        return ""
    if str(acct) == str(target.get("account")) or str(acct) not in folders:
        return src
    dest = os.path.join(folders[str(acct)], "projects", os.path.basename(os.path.dirname(src)),
                        os.path.basename(src))
    if os.path.abspath(dest) == os.path.abspath(src):
        return src
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    part = dest + ".part"
    shutil.copyfile(src, part)
    os.replace(part, dest)
    return dest


def leaves(n: dict) -> list:
    """A tab's pane ids, in the order the page reads them."""
    return [p for c in n["children"] for p in leaves(c)] if "split" in n else [n["pane"]]


def home(tree: list, starter: str) -> tuple:
    """Where a row with no place lands, as (window, tab): the starter's tab, the first live one, or a new window."""
    tabs = [(f"L:{w['window']}", f"L:{t['tab']}", leaves(t["root"])) for w in tree for t in w["tabs"]]
    return next(((w, t) for w, t, ps in tabs if starter in ps),
                next(((w, t) for w, t, _ in tabs), ("N1", "N1")))


def fill(rows: list, free, place: tuple, opened, nn: str) -> None:
    """What a row left unset takes: its place, number, browser name and card pos, never its account or model."""
    for r in rows:
        if not browser(r) and type(r.get("n")) is int:  # left a number, its claim would never be seen
            r["n"] = f"{r['n']:02d}"
    taken = {r.get("n") for r in rows if not browser(r) and r.get("n")}
    ks = {browser_number(nn, r.get("name")) for r in rows if browser(r)}
    top = max([r["pos"] for r in rows if isinstance(r.get("pos"), int)], default=-1)
    for r in rows:
        if not isinstance(r.get("pos"), int):
            top += 1
            r["pos"] = top
        if not r.get("win"):
            r["win"], r["tab"] = place
        r.setdefault("at", None)
        if browser(r):
            if not r.get("name"):
                r["name"] = browser_name(nn, ks, opened)
                ks.add(browser_number(nn, r["name"]))
            continue
        if not r.get("n"):
            r["n"] = next((n for n in free(r) if n not in taken), "")
            taken.add(r["n"])


def settle(rows: list, tree: list, starter: str) -> None:
    """Give each row, in launch order, a place standing in `tree`, iTerm's layout, a gone one falling back."""
    live = {f"L:{w['window']}": {f"L:{t['tab']}": leaves(t["root"]) for t in w["tabs"]} for w in tree}
    place = home(tree, starter)
    new = lambda k: str(k or "").startswith("N")
    for i, r in enumerate(rows):
        win, tab = str(r.get("win") or ""), str(r.get("tab") or "")
        tabs = list(live.get(win, {})) + [s.get("tab") for s in rows if s.get("win") == win and new(s.get("tab"))]
        if not (win in live or new(win)) or tab not in tabs:
            win, tab = place
        r["win"], r["tab"] = win, tab
        here = live.get(win, {}).get(tab, [])
        before = [s for s in rows[:i] if s["win"] == win and s["tab"] == tab]
        ids = [f"p:{p}" for p in here] + [f"r:{s['uid']}" for s in before]
        at = r.get("at") if isinstance(r.get("at"), dict) else {}
        if not ids:
            r["at"] = None
        elif at.get("anchor") not in ids or at.get("side") not in iterm.SIDES:
            r["at"] = {"anchor": f"r:{before[-1]['uid']}" if before
                       else f"p:{starter}" if starter in here else f"p:{here[-1]}", "side": "down"}


def place(row: dict, made: dict, windows: dict) -> str:
    """Open one row's pane where it was placed, beside earlier rows' `made` panes; its id, or empty."""
    pane = open_pane(row, made, windows)
    note(row, pane, "pane opened", True if pane else iterm.why() or False)
    return pane


def open_pane(row: dict, made: dict, windows: dict) -> str:
    """place's work, on iTerm."""
    web = address(row) if browser(row) else ""
    at, win = row.get("at"), str(row.get("win", ""))
    if at:
        a = str(at.get("anchor", ""))
        target = a[2:] if a.startswith("p:") else made.get(a[2:], "")
        if not target:
            return ""
        pane = iterm.split(target, at.get("side", ""), web)[0]
        if not pane:
            # A split that fails once often opens a second later.
            time.sleep(1)
            pane = iterm.split(target, at.get("side", ""), web)[0]
        return pane
    if win.startswith("L:"):
        return iterm.tab(win[2:], web)[0]
    if win in windows:
        return iterm.tab(windows[win], web)[0]
    pane, windows[win] = iterm.window(web)
    return pane


# What a launch gave way on, by row uid, a line each: a number taken, an
# account past its limit or logged out. A fire in this program prints them.
SAID: dict = {}


def why_not(account: str) -> str:
    """Why ACCOUNT cannot take a launch now, logged out or past a limit, or empty."""
    import finish  # it imports half of lib/, so only a launch loads it
    if not (accounts.login(account).get("oauthAccount") or {}).get("accountUuid"):
        return "logged out"
    return "past its limit" if finish.past(account) else ""


def settled(row: dict, account: str) -> str:
    """The account ROW launches on: ACCOUNT, or the next that can take it, the give-way said in SAID."""
    why = why_not(account)
    if not why:
        return account
    order = accounts.read()["order"]
    for other in (accounts.take() for _ in order) if order else accounts.KNOWN:
        if other != account and not why_not(other):
            gave(row, f"account {account} is {why}, so it runs on account {other}")
            return other
    gave(row, f"account {account} is {why}, and no other account System allows is free, so it runs on it anyway")
    return account


def gave(row: dict, line: str) -> None:
    """Say one give-way of ROW's: in SAID, and in its log."""
    SAID.setdefault(row.get("uid"), []).append(line)
    note(row, row.get("pane", ""), "gave way", line)


def start(row: dict, pane: str, by: str = "") -> None:
    """Start what runs in a new pane: a browser named, a session's boot line typed, its launcher BY."""
    # A session's account is given here, once its pane is open, so a launch that never opens takes no turn.
    if browser(row):
        if row.get("name") and not own_page(row):
            iterm.name(pane, row["name"], wait=True)
        return
    if outside(row):
        seated(row, pane, by)
        WATCHED[pane] = row
        panes.settle(pane)
        note(row, pane, "boot line typed", panes.say(pane, line(row)))
        return
    row["account"] = settled(row, swap(row, row.get("account") or given(row)))
    if row.get("clone"):
        note(row, pane, "transcript carried", carry(cloned(str(row["clone"])), row["account"]))
    WATCHED[pane] = row
    panes.settle(pane)
    note(row, pane, "boot line typed", panes.say(pane, line(row)))


def seated(row: dict, pane: str, by: str = "") -> None:
    """An outside AI's seat, its account, record and first message, BY's, made before its pane starts it."""
    # Here, since no outside AI claims a number itself.
    n, co = row["n"], outside(row)
    if row["ai"] == co:
        row["ai"] = ais.roomiest(co)
    # What the page shows picked is what starts: its own settings may hold another.
    offered = ais.offers(co)
    row["model"] = row.get("model") or offered["model"]
    if offered["effort"] in next((e for m, _, e in offered["models"] if m == row["model"]), []):
        row["effort"] = row.get("effort") or offered["effort"]
    words = registry.kebab(named(row))
    title = f"{n}-{words}" if words else n
    # A mission's objectives sit in its lead's folder: its lock opens that one file, tools/outside-ai.py's lock().
    file = mission_file(row)
    marks = os.path.join(os.path.dirname(file), f"{row['mission']}-objectives.md") if file else ""
    registry.write({"number": n, "title": title, "session_id": str(uuid.uuid4()), "pid": 0, "pane": pane,
                    "cwd": panes.ROOT, "account": "", "ai": row["ai"], "transcript": "",
                    **({"objectives": marks} if marks else {}),
                    "claimed": time.strftime("%Y-%m-%dT%H:%M:%S")})
    message = str(row.get("message", "")).strip() or "Wait for my first message. Until then, change nothing."
    first = (f"{registry.OPENS}{n}, named {title}. You read everything here, and write only "
             f".claude/state/sessions/{n}/{', library/' if co == 'codex' else ''} and code/prototypes/"
             f"{f', and mark {marks}' if marks else ''}"
             f"{f'. You build code only in your copy, {ais.build_copy(n)}' if co == 'codex' or prototype_asked.draws(n) else ''}. "
             f"My Mac refuses the rest. A change "
             f"you would make elsewhere goes in your folder, as a proposal.\n\n{message}\n")
    registry.write_whole(os.path.join(registry.folder(n), registry.FIRST), first)
    # It rides the boot line, so panes.say never sees it: its typer is kept here.
    typist.note(n, first, by or typist.LAUNCH)


def reusable(row: dict) -> bool:
    """Whether a failed row's pane stands open with only its shell running, for Launch again to type there."""
    pane = row.get("pane")
    return bool(pane) and pane in (panes.terminals() or {}) and panes.programs(pane) == []


def kept(row: dict, pane: str, made: dict) -> dict:
    """What a failed row keeps for Launch again: its pane, its tab, and its neighbour as a pane."""
    # The neighbour as a pane, since its row leaves the file once its session is live.
    keep = {"pane": pane}
    at = row.get("at")
    if isinstance(at, dict) and str(at.get("anchor", "")).startswith("r:") and made.get(at["anchor"][2:]):
        keep["at"] = {**at, "anchor": f"p:{made[at['anchor'][2:]]}"}
    for w in iterm.tree():
        for t in w["tabs"]:
            if pane in leaves(t["root"]):
                keep.update(win=f"L:{w['window']}", tab=f"L:{t['tab']}")
    return keep


def renamed(session_id: str, title: str) -> bool:
    """Whether Claude Code's own record, in any listed account, already carries the new title."""
    for base in registry.LIVE:
        for f in glob.glob(os.path.join(base, "sessions", "*.json")):
            try:
                with open(f) as fh:
                    d = json.load(fh)
            except (OSError, ValueError):
                continue
            if d.get("sessionId") == session_id and d.get("name") == title:
                return True
    return False


def arrive(row: dict, pane: str, by: str = "") -> bool:
    """Wait for the session to claim its number, then hand it its message; False, with row["why"], when it failed."""
    # The claim's /rename is waited for first: a message typed before it lands joins onto it.
    # A boot line can be lost too: STARTED seconds on, no Claude in the pane, it is typed again.
    # Claude Code's records are read fresh: one a second old can miss a session just started.
    end = time.time() + registry.CLAIM
    own = registry.folder(row["n"])

    def claimed() -> dict:
        rec = registry.entries().get(row["n"]) or {}
        pid = registry.pid_of(rec, registry.claude_records(fresh=True)) if rec else 0
        return rec if pid and panes.pane(rec, pid) == pane else {}

    def standing() -> list:
        paths = [own, os.path.join(own, registry.RECORD)] + registry.watched(())
        return [(p, os.stat(p).st_ino if os.path.exists(p) else 0) for p in paths]

    rec = claimed()
    check, typed = time.time() + STARTED, 0
    while not rec and time.time() < end:
        was = standing()
        hear.until(lambda: bool(claimed()) or standing() != was,
                   files=[p for p, _ in was], seconds=min(end, check) - time.time())
        rec = claimed()
        if rec or time.time() < check:
            continue
        running = panes.programs(pane)
        note(row, pane, "programs in its pane", running)
        if running is None:
            check = time.time() + 1
        elif running if outside(row) else any(c.split()[0].rsplit("/", 1)[-1] == "claude" for c in running):
            check = end
        elif typed < RETYPES:
            typed += 1
            panes.settle(pane)
            note(row, pane, "boot line typed again", panes.say(pane, line(row)))
            check = time.time() + STARTED
        else:
            row["why"] = f"{ais.COMPANIES[ais.company(row)]} never started in its pane."
            note(row, pane, "failed", row["why"])
            return False
    if not rec:
        row["why"] = f"{row['n']} never claimed its number."
        note(row, pane, "failed", row["why"])
        return False
    note(row, pane, "claimed", rec.get("session_id", ""))
    if by and by != row["n"]:
        held = registry.entries()
        said, work, purpose = (str(row.get(k) or "") for k in ("message", "work", "for"))
        with open(os.path.join(registry.folder(row["n"]), registry.RECORD)) as f:
            registry.write({**json.load(f), **ties.tie(by, held, ties.for_me(said, work, purpose), draws(row))})
        # Launched by my advisor, or a session on its list: it joins that list.
        advising.adopt(by, row["n"])
        # Its finish wakes its launcher, with nothing armed by hand. An advisor's launch is refused without --for me,
        # so there that flag alone keeps its finish and break waking it, never its question: lib/follow.py's unheard().
        forced = purpose == "me" and advising.seated(str((held.get(by) or {}).get("title", "")))
        follows.launched(by, row["n"], ties.for_me(said, work, "" if forced else purpose))
    registry.write_whole(os.path.join(registry.folder(row["n"]), NAMED),
                         json.dumps({k: row[k] for k in ("model", "effort") if row.get(k)}) + "\n")
    if outside(row):
        # Its first message rode its boot line, and its name its record. Only the launch's hold is left to drop.
        try:
            os.remove(os.path.join(registry.folder(row["n"]), registry.RESERVED))
        except OSError:
            pass
        # A Claude session writes itself into its plan as it claims: hooks/0-session.py. This one claims nothing.
        plans.claim(row["n"])
        note(row, pane, "first message typed", True)
        return True
    named = lambda: renamed(rec.get("session_id"), rec.get("title"))
    if not hear.until(named, files=registry.watched(()),
                      seconds=min(RENAME, max(0.0, end - time.time()))):
        # Nothing checks the claim's rename. A rename typed and never sent
        # would join this one, so the prompt is emptied first.
        panes.settle(pane)
        note(row, pane, "rename typed again", panes.say(pane, f"/rename {rec.get('title')}"))
        hear.until(named, files=registry.watched(()), seconds=max(0.0, end - time.time()))
    # The rename is typed, then lands. A second lets it land.
    time.sleep(1)
    message = " ".join(str(row.get("message", "")).split())
    if row.get("drive") is True:
        message = f"/team-drive itself {message}".strip()
    if message:
        typed = panes.say(pane, message, by=by or typist.LAUNCH, to=row["n"])
        note(row, pane, "first message typed", typed)
        if not typed:
            row["why"] = f"{row['n']} started, but its first message did not reach it."
            return False
    return True


# ---- a launch page's file ---------------------------------------------------------

FILE = "launch.json"


class Locked:
    """One writer at a time on every launch page's file, across threads and processes, by a folder lock."""
    # 1100, a launch, a scheduled fire and the app door each run apart, and each marks rows.

    def __init__(self):
        self.one, self.fd = threading.Lock(), -1

    def __enter__(self):
        self.one.acquire()
        try:
            self.fd = os.open(registry.WORK, os.O_RDONLY)
            fcntl.flock(self.fd, fcntl.LOCK_EX)
        except OSError:
            # No sessions folder stands yet, so no other process writes one.
            pass

    def __exit__(self, *left):
        if self.fd >= 0:
            os.close(self.fd)
        self.fd = -1
        self.one.release()


LOCK = Locked()
MOVES = "moves"
LAYOUTS = "layouts"

# The key that marks a page the drive fires itself, as its missions turn
# ready. A fire writes "needs"; its value is never read.
AFTER = "after"
# The key that launches a page's rows as my own page's: naming no session.
ALONE = "alone"

# My own page's number. No session is behind it.
MINE = "00"

# What a row may carry. Anything else in the file is dropped on save.
KEYS = ("uid", "kind", "n", "name", "message", "ai", "account", "model", "effort", "drive", "advisor", "driver",
        "follower", "clone", "chrome", "mission", "site", "win", "tab", "at", "pos", "status", "pane", "by")
# The running session each relation pill of a row names: successor.relate() sets each once it launches.
RELATIONS = ("advisor", "driver", "follower")


def path(nn: str) -> str:
    return os.path.join(registry.folder(nn), FILE)


def logfile(nn: str) -> str:
    """This page's launch log, beside its file: LOG."""
    return os.path.join(os.path.dirname(path(nn)), LOG)


class Unreadable(ValueError):
    """A launch page's file that stands and cannot be read."""


def whole(nn: str) -> dict:
    """The page's whole file, {} with none, or Unreadable."""
    for _ in range(10):  # a session's own write can leave it half-written for a moment
        try:
            with open(path(nn)) as f:
                got = json.load(f)
            if isinstance(got, dict):
                return got
        except OSError:
            return {}
        except ValueError:
            pass
        time.sleep(0.02)
    raise Unreadable(f"{path(nn)} cannot be read")


def standing(nn: str) -> dict:
    """whole(nn), or {} for a file that cannot be read: what a reader shows."""
    try:
        return whole(nn)
    except Unreadable:
        return {}


def read(nn: str) -> list:
    """Every row, as the file holds it, its account as text, never writing."""
    rows = standing(nn).get("rows", [])
    rows = [r for r in rows if isinstance(r, dict)] if isinstance(rows, list) else []
    return [{**r, "account": str(r["account"])} if r.get("account") not in (None, "") else r for r in rows]


def moves(nn: str) -> list:
    """The moves waiting for this page's launch."""
    got = standing(nn).get(MOVES, [])
    return got if isinstance(got, list) else []


def layouts(nn: str) -> list:
    """The preview's target shapes for the tabs with planned moves."""
    got = standing(nn).get(LAYOUTS, [])
    return got if isinstance(got, list) else []


def scheduled(nn: str) -> str:
    """The page's after key while the drive fires it, or "" when my press launches it."""
    got = standing(nn).get(AFTER, "")
    return got if isinstance(got, str) else ""


def alone(nn: str) -> bool:
    """Whether this page's rows launch naming no session, as my own page's do."""
    return standing(nn).get(ALONE) is True


def numbered(rows: list) -> list:
    """Give each row lacking one a uid, past the highest held; returns those it gave one."""
    top = max([r["uid"] for r in rows if isinstance(r.get("uid"), int)], default=0)
    fresh = []
    for r in rows:
        if not isinstance(r.get("uid"), int):
            top += 1
            r["uid"] = top
            fresh.append(r)
    return fresh


def load(nn: str) -> list:
    """Every row, each with a uid; what a row left unnamed stays so, following System until it launches."""
    rows = read(nn)
    if not rows:
        return []
    if numbered(rows):
        save(nn, rows)
    return rows


def given(row: dict) -> str:
    """The account System gives a session row naming none: my rule's, else the order's next, its turn taken."""
    now = default()
    return accounts.ruled(row.get("model") or now["model"], row.get("effort") or now["effort"]) or accounts.take()


def system(row: dict, key: str) -> str:
    """What System gives a session row's account, model or effort."""
    if key == "account":
        return given(row)
    return default()[key]


def save(nn: str, rows: list, planned=None, shapes=None) -> None:
    """Write the rows whole at once; no row left, no file and no log."""
    whole(nn)  # raises on a file that stands unreadable, so it is never written over
    if not rows:
        for gone in (logfile(nn), path(nn)):
            try:
                os.remove(gone)
            except OSError:
                pass
        if nn == MINE:
            try:
                os.rmdir(registry.folder(nn))
            except OSError:
                pass
        return
    if nn == MINE:
        os.makedirs(registry.folder(nn), exist_ok=True)
    after, single = scheduled(nn), alone(nn)
    planned = moves(nn) if planned is None else planned
    shapes = layouts(nn) if shapes is None else shapes
    put(nn, {**({AFTER: after} if after else {}), **({ALONE: True} if single else {}),
             **({MOVES: planned} if planned else {}), **({LAYOUTS: shapes} if shapes else {}),
             "rows": [{k: r[k] for k in KEYS if k in r} for r in rows]})


def put(nn: str, d: dict) -> None:
    """The page's whole file, swapped in at once, keeping its birth."""
    registry.rewrite(path(nn), json.dumps(d, indent=2) + "\n")


def launcher(nn: str) -> str:
    """The session this page's rows name as their launcher: its own, unless alone or mine."""
    return "" if nn == MINE or alone(nn) else nn


def mark(nn: str, uid: int, status, keep: dict | None = None) -> None:
    """Set one row's status and what it keeps, or remove the row once live, a row beside it now beside its pane."""
    with LOCK:
        rows = load(nn)
        if status is None:
            rows = [r for r in rows if r["uid"] != uid]
            for r in rows:
                if keep and (r.get("at") or {}).get("anchor") == f"r:{uid}":
                    r["at"]["anchor"] = f"p:{keep['pane']}"
        else:
            for r in rows:
                if r["uid"] == uid:
                    r.update(keep or {}, status=status)
        save(nn, rows)


def unboot(nn: str, why: str = "its launch was cut short", spared=()) -> None:
    """Fail each row left booting with nothing running it, which would lock the page, but `spared`."""
    with LOCK:
        rows = load(nn)
        cut = lambda r: r.get("status") == "booting" and r["uid"] not in spared
        if not any(cut(r) for r in rows):
            return
        for r in rows:
            if cut(r) and r.get("n"):
                registry.release(r["n"])
                note({**r, "log": logfile(nn)}, r.get("pane", ""), "failed", why)
        save(nn, [dict(r, status=f"failed: {why}. Launch again.") if cut(r) else r for r in rows])


def typed(nn: str) -> set:
    """The numbers whose first message this page's launch log shows typed."""
    try:
        with open(logfile(nn)) as f:
            steps = [json.loads(s) for s in f if s.strip()]
    except (OSError, ValueError):
        return set()
    return {s.get("n") for s in steps if s.get("step") == "first message typed" and s.get("answer") is True}


# ---- a launch page's launch ---------------------------------------------------------

def follow(nn: str, row: dict, pane: str, by: str, made: dict) -> None:
    """A session row leaves the file once its session is live, or keeps its pane for Launch again."""
    try:
        if arrive(row, pane, by):
            mark(nn, row["uid"], None, {"pane": pane})
            try:
                import successor  # it loads this module
                successor.say_back(by, row["n"], str(row.get("message") or ""))
                successor.relate(row["n"], row)
            except Exception:
                traceback.print_exc()
            return
        why = row["why"]
    except Exception as e:
        traceback.print_exc()
        why = f"{type(e).__name__}: {e}."
        note(row, pane, "failed", why)
    finally:
        WATCHED.pop(pane, None)
    registry.release(row["n"])
    mark(nn, row["uid"], f"failed: {why}", kept(row, pane, made))


def move_problems(planned: list, rows: list, wins: list) -> list:
    """Refuse moves whose panes or destinations no longer share their tab."""
    tabs = {(f"L:{w['window']}", f"L:{t['tab']}"): set(leaves(t["root"]))
            for w in wins for t in w["tabs"]}
    for m in planned:
        if not isinstance(m, dict) or m.get("side") not in iterm.SIDES:
            return ["A planned move is invalid. Undo it and arrange again."]
        place = (m.get("win"), m.get("tab"))
        ids = {f"p:{p}" for p in tabs.get(place, set())}
        ids.update(f"r:{r['uid']}" for r in rows if (r.get("win"), r.get("tab")) == place)
        if m.get("source") not in ids or m.get("anchor") not in ids or m["source"] == m["anchor"]:
            return ["A planned pane moved or disappeared. Undo the moves and arrange again."]
    return []


def shape_problems(planned: list, shapes: list, rows: list, wins: list) -> list:
    """Require each affected tab's complete, unambiguous target shape."""
    wanted = {(m.get("win"), m.get("tab")) for m in planned if isinstance(m, dict)}
    tabs = {(f"L:{w['window']}", f"L:{t['tab']}"): set(leaves(t["root"]))
            for w in wins for t in w["tabs"]}
    seen_tabs = set()
    try:
        for shape in shapes:
            place = (shape["win"], shape["tab"])
            if place not in tabs or place in seen_tabs:
                raise ValueError()
            seen_tabs.add(place)
            refs = []
            def visit(n, parent=None):
                if set(n) == {"ref"} and isinstance(n["ref"], str):
                    refs.append(n["ref"])
                    return
                if (set(n) != {"split", "children"} or n["split"] not in ("columns", "rows")
                        or n["split"] == parent or not isinstance(n["children"], list)
                        or len(n["children"]) < 2):
                    raise ValueError()
                for child in n["children"]:
                    visit(child, n["split"])
            visit(shape["root"])
            expected = {f"p:{p}" for p in tabs[place]}
            expected.update(f"r:{r['uid']}" for r in rows if (r.get("win"), r.get("tab")) == place)
            if len(refs) != len(set(refs)) or set(refs) != expected:
                raise ValueError()
        if seen_tabs != wanted:
            raise ValueError()
    except (TypeError, KeyError, ValueError, RecursionError):
        return ["The planned layout changed. Undo the moves and arrange again."]
    return []


def layout_spec(shapes: list, made: dict) -> dict:
    """Replace preview row references with the panes that were opened."""
    def convert(n):
        if "ref" in n:
            ref = n["ref"]
            pane = ref[2:] if ref.startswith("p:") else made[ref[2:]]
            return {"session_id": pane}
        return {"vertical": n["split"] == "columns", "children": [convert(c) for c in n["children"]]}
    return {"tabs": [{"tab_id": s["tab"][2:], "root": convert(s["root"])} for s in shapes]}


def layout_matches(spec: dict, wins: list, exact: bool = False) -> bool:
    """Check that no unexpected pane would be affected; optionally check shape."""
    tabs = {t["tab"]: t["root"] for w in wins for t in w["tabs"]}
    def ids(n):
        return [n["session_id"]] if "session_id" in n else [v for c in n["children"] for v in ids(c)]
    def actual(n):
        if "split" not in n:
            return {"session_id": n["pane"]}
        return {"vertical": n["split"] == "columns", "children": [actual(c) for c in n["children"]]}
    return all(t["tab_id"] in tabs and (actual(tabs[t["tab_id"]]) == t["root"] if exact
               else set(leaves(tabs[t["tab_id"]])) == set(ids(t["root"]))) for t in spec["tabs"])


def go(nn: str) -> None:
    """Open every booting row's pane, in row order, and start it; an error ends only its row."""
    waits: list = []
    try:
        opening(nn, waits)
    except Exception:
        traceback.print_exc()
    for t in waits:
        t.join()
    unboot(nn, "its launch stopped on an error")


def opening(nn: str, waits: list) -> None:
    """go's work, each session's wait joining `waits` on a thread of its own."""
    with LOCK:  # the launcher is read first: the file goes with its last row
        rows = [dict(r, log=logfile(nn)) for r in load(nn) if r.get("status") == "booting"]
        by, planned, shapes = launcher(nn), moves(nn), layouts(nn)
    if planned:
        now = iterm.tree()
        if move_problems(planned, rows, now) or shape_problems(planned, shapes, rows, now):
            for r in rows:
                if not browser(r):
                    registry.release(r["n"])
                mark(nn, r["uid"], "failed: arrangement changed before launch.")
            return
    made, windows, opened = {}, {}, []
    def stopped(r, e):
        traceback.print_exc()
        if not browser(r):
            registry.release(r["n"])
        note(r, r.get("pane", ""), "failed", f"{type(e).__name__}: {e}")
        mark(nn, r["uid"], f"failed: {type(e).__name__}: {e}.")
    def start_one(r, pane):
        try:
            if browser(r):
                mark(nn, r["uid"], None, {"pane": pane})
                threading.Thread(target=start, args=(r, pane)).start()
            else:
                start(r, pane, by)
                # Its pane and account are saved, so a launch picked up resumes it.
                mark(nn, r["uid"], "booting", {"pane": pane, **({"ai": r["ai"]} if outside(r) else
                                                                {"account": r.get("account", "")})})
                t = threading.Thread(target=follow, args=(nn, r, pane, by, made))
                t.start()
                waits.append(t)
        except Exception as e:
            stopped(r, e)
    for r in rows:
        try:
            # A planned layout counts every open pane as its own, so only a
            # plain launch reuses a failed row's pane.
            if not planned and reusable(r):
                pane = r["pane"]
                note(r, pane, "pane reused", True)
            else:
                pane = place(r, made, windows)
        except Exception as e:
            stopped(r, e)
            continue
        if not pane:
            if not browser(r):
                registry.release(r["n"])
            mark(nn, r["uid"], f"failed: {iterm.unopened()}")
            continue
        made[str(r["uid"])] = pane
        if planned:
            opened.append((r, pane))
        else:
            start_one(r, pane)
    if not planned:
        return
    # No existing pane moves until every new pane is open. A failure closes
    # only these unstarted panes; existing sessions are never closed.
    if len(opened) == len(rows):
        safe = verified = False
        refused = ""
        try:
            spec = layout_spec(shapes, made)
            safe = layout_matches(spec, iterm.tree())
            applied = safe and iterm.apply_layout(spec)
            # Too old an iTerm2 refuses the move in one line, ending
            # "Nothing moved.": the rows read it in place of their own.
            if safe and not applied and iterm.why().endswith("Nothing moved."):
                refused = iterm.why()
            verified = applied and layout_matches(spec, iterm.tree(), exact=True)
        except Exception:
            traceback.print_exc()
        if not verified:
            for r, pane in opened:
                closed = iterm.close(pane)
                if not browser(r):
                    registry.release(r["n"])
                note_ = (refused[:1].lower() + refused[1:-1] if refused
                         else "arrangement stopped; existing panes may have moved" if safe
                         else "arrangement changed before launch")
                if not closed:
                    note_ += "; an unstarted pane could not be closed"
                mark(nn, r["uid"], "failed: " + note_ + ".")
            return
        with LOCK:
            save(nn, load(nn), [], [])
    else:
        # Some pane failed to open. Do not change any existing session.
        for r, pane in opened:
            closed = iterm.close(pane)
            if not browser(r):
                registry.release(r["n"])
            mark(nn, r["uid"], "failed: arrangement was not applied"
                 + ("; an unstarted pane could not be closed" if not closed else "") + ".")
        return
    for r, pane in opened:
        start_one(r, pane)


def picked_up(nn: str) -> None:
    """A launch whose program died, picked up by a new one, each row going on from where its log stops."""
    with LOCK:
        rows = [dict(r, log=logfile(nn)) for r in load(nn) if r.get("status") == "booting"]
    if not rows:
        return
    done, open_ = typed(nn), panes.terminals() or {}
    spared, waits = set(), []
    for r in rows:
        if browser(r) or not r.get("pane"):
            continue
        if r.get("n") in done:
            mark(nn, r["uid"], None)
        elif r["pane"] in open_:
            note(r, r["pane"], "resumed by a new launch", True)
            WATCHED[r["pane"]] = r
            t = threading.Thread(target=follow, args=(nn, r, r["pane"], launcher(nn), {}))
            t.start()
            waits.append(t)
        else:
            continue
        spared.add(r["uid"])
    unboot(nn, spared=spared)
    for t in waits:
        t.join()


# ---- one launch of a page at a time, as a program of its own ----------------------

# The program a press starts: tools/launch.py page NN.
PROGRAM = [sys.executable, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                        "tools", "launch.py"), "page"]


def held_at(nn: str) -> str:
    """The file whose lock a launch of session NN's page holds while it runs."""
    return os.path.join(os.path.dirname(registry.WORK), "launches", f"{nn}.lock")


def claim(nn: str) -> int:
    """The lock of session NN's page's launch, taken, held till closed or its process ends; -1 while held elsewhere."""
    os.makedirs(os.path.dirname(held_at(nn)), exist_ok=True)
    fd = os.open(held_at(nn), os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        return -1
    return fd


def running(nn: str) -> bool:
    """Whether a launch of session NN's page runs now, in any process."""
    fd = claim(nn)
    if fd < 0:
        return True
    os.close(fd)
    return False


def run(nn: str, fd: int = -1, resume: bool = False) -> None:
    """Session NN's page's launch, in this process, holding its lock `fd`, or none while another holds it."""
    if fd < 0:
        fd = claim(nn)
        if fd < 0:
            return
    try:
        (picked_up if resume else go)(nn)
    finally:
        os.close(fd)


def begin(nn: str, fd: int, resume: bool = False) -> None:
    """Session NN's page's launch, started as its own program taking over lock `fd`, logged beside it."""
    # Its own session, so 1100 stopping never stops it.
    try:
        with open(os.path.join(os.path.dirname(held_at(nn)), f"{nn}.log"), "ab") as log:
            subprocess.Popen([*PROGRAM, nn, "--held", str(fd)] + (["--resume"] if resume else []),
                             stdin=subprocess.DEVNULL, stdout=log, stderr=log, pass_fds=(fd,),
                             start_new_session=True, cwd=registry.ROOT)
    finally:
        os.close(fd)
