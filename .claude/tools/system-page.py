#!/usr/bin/env python3
"""system-page.py — System, 1100's page at /system. Imported, never run."""

import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import accounts  # noqa: E402
import chart  # noqa: E402
import clock_watch  # noqa: E402
import context  # noqa: E402
import finish  # noqa: E402
import healthchecks  # noqa: E402
import live  # noqa: E402
import models  # noqa: E402
import page  # noqa: E402
import ports  # noqa: E402
import project  # noqa: E402
import reader  # noqa: E402
import registry  # noqa: E402
import roads  # noqa: E402
import serve  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = serve.PORT
# Every view: the launch page's pills, the handover page's thresholds.
views = page.tool("dashboard-views")

# Band 00 is the project's own, as .claude/project.json names it: one
# group per layer, port by port.
BAND = project.BAND
PORTS = [p for _, group in BAND for p, _ in group]

# Shown first in band 00, never started with it. A database that listens
# can still refuse every query, so its dot asks the database itself. A
# project naming none shows no dot.
DATABASE = ("Database", [(ports.POSTGRES, project.DATABASE["name"])]) if project.DATABASE else None


# ---- the system -----------------------------------------------------------------

def band_state() -> dict:
    # Serial checks at a quarter second each would make the page crawl.
    # They are independent, so they run at once.
    if not PORTS:
        return {}
    with ThreadPoolExecutor(max_workers=len(PORTS)) as pool:
        return dict(zip(PORTS, pool.map(ports.answering, PORTS)))


# Where band-start.py names each failed server, by its package's folder.
FAILED = page.tool("band-start").failed(serve.ROOT)


def fallen() -> dict:
    """Each band-00 port whose server failed, with band-start.py's entry for it."""
    try:
        with open(FAILED) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    # A port's package sits at code/<its layer>/<its part>, or code/<its layer> when they share a name.
    slug = lambda words: words.lower().replace(" ", "-")
    folder = lambda label, name: os.path.join("code", slug(label), *([] if name == label else [slug(name)]))
    return {p: got[folder(label, name)] for label, group in BAND for p, name in group
            if folder(label, name) in got}


def processes(pids) -> dict:
    """Each running pid's process name, in one ps call."""
    wanted = sorted({str(p) for p in pids if p > 0})
    if not wanted:
        return {}
    r = subprocess.run(["/bin/ps", "-o", "pid=,ucomm=", "-p", ",".join(wanted)],
                       capture_output=True, text=True)
    out = {}
    for line in r.stdout.splitlines():
        pid, _, name = line.strip().partition(" ")
        if pid.isdigit():
            out[int(pid)] = name.strip()
    return out


def outside() -> tuple:
    """Band 00's state, and each port listening outside band 00 and 1100, as (port, process)."""
    found = {p: pid for p, pid in ports.listeners().items()
             if p not in PORTS and p not in (PORT, ports.POSTGRES)}
    names = processes(found.values())
    return ({**band_state(), **({ports.POSTGRES: ports.database()} if DATABASE else {})},
            [(p, names.get(found[p], "?")) for p in sorted(found)])


class Unfollowed(urllib.request.HTTPRedirectHandler):
    """A redirect is an answer: it is never followed."""

    def redirect_request(self, *args, **kwargs):
        return None


ASK = urllib.request.build_opener(Unfollowed)


def answers(address: str) -> bool:
    """Whether a deployed address answers, below 500."""
    # Cloudflare refuses Python's own user agent, error 1010.
    asked = urllib.request.Request(address, method="HEAD", headers={"User-Agent": "Mozilla/5.0"})
    try:
        with ASK.open(asked, timeout=5) as got:
            return got.status < 500
    except urllib.error.HTTPError as e:
        return e.code < 500
    except (OSError, ValueError):
        return False


def remote() -> tuple:
    """Whether the tunnel sharing band 00 runs, and whether each deployed address answers."""
    match = project.SHARED["match"]
    tunnel = bool(match) and subprocess.run(["/usr/bin/pgrep", "-f", match], capture_output=True).returncode == 0
    held = project.DEPLOYED
    if not held:
        return tunnel, {}
    with ThreadPoolExecutor(max_workers=len(held)) as pool:
        return tunnel, dict(zip(held, pool.map(answers, held.values())))


def seen() -> tuple:
    """outside(), read now, as the app door asks it."""
    return outside()


def other(titles: dict, listening: list) -> list:
    """Each other port listening, as (port, process, session name)."""
    out = []
    for p, proc in listening:
        nn = f"{p % 100:02d}"
        out.append((p, proc, (titles.get(nn) or f"no session {nn}") if ports.in_scheme(p) else ""))
    return out


SYSTEM_STYLE = "<style>\n" + page.shared("system.css") + "</style>\n"


def section(title: str, cards: str, name: str = "") -> str:
    """One section: its title over its cards."""
    own = f' {name}" id="{name}' if name else ""
    return f'<div class="lbl">{title}</div><div class="use{own}">{cards}</div>'


# The order System shows the model families in, whatever the launch page's. Any other follows, as offered.
FAMILIES = ("fable", "opus", "sonnet", "haiku")


def offered() -> list:
    """The launch page's models, as (family, label, shade), in FAMILIES' order."""
    found = [(models.family(v) or v, label, shade) for v, label, shade in views.launcher.offered()]
    return sorted(found, key=lambda f: FAMILIES.index(f[0]) if f[0] in FAMILIES else len(FAMILIES))


def rule_part(rule: dict, bans: dict) -> str:
    """My account rule: one card per model family, its ban line first, then a line per effort."""
    accts = [(a, a, shade) for a, _, shade in views.launcher.ACCOUNTS]

    def card(family: str, label: str) -> str:
        off = bans.get(family, [])
        gone = '<span class="gone">banned everywhere</span>' if off and len(off) == len(accts) else ""
        ban = (f'<div class="order ban"><span class="lbl">ban</span><span class="pills" data-k="ban" '
               f'data-family="{page.esc(family)}">' + "".join(
                   f'<button type="button" data-v="{page.esc(a)}" class="{"on" if a in off else ""}" '
                   f'aria-pressed="{"true" if a in off else "false"}" '
                   f'aria-label="Ban {page.esc(label)} on claude-{page.esc(a)}">{page.esc(word)}</button>'
                   for a, word, _ in accts) + '</span></div>')
        lines = "".join(
            f'<div class="order"><span class="lbl">{page.esc(effort)}</span><span class="pills" data-k="rule" '
            f'data-family="{page.esc(family)}" data-effort="{page.esc(effort)}">' + "".join(
                f'<button type="button" data-v="{page.esc(a)}" '
                f'class="{" ".join(c for c in ("on" if a == on else "", "x" if a in off else "") if c)}" '
                f'style="--g:{shade}" title="claude-{page.esc(a)}" aria-label="claude-{page.esc(a)}">'
                f'{page.esc(word)}</button>' for a, word, shade in accts) + '</span></div>'
            for effort, _, _ in views.launcher.EFFORTS for on in [rule.get(family, {}).get(effort, "")])
        return f'<div class="grp"><div class="lbl">{page.esc(label)}{gone}</div>{ban}{lines}</div>'

    cards = "".join(card(family, label) for family, label, _ in offered())
    return section("Account rule", cards, "rule")


def lands(row: dict, rule: dict, bans: dict) -> tuple:
    """Where a chart row's launch lands: ("green", ""), ("gold", why) on its backup, ("red", why) refused."""
    on = lambda m, e: rule.get(m, {}).get(e or "medium", "")
    a = on(row["model"], row["effort"])
    if not a or a not in bans.get(row["model"], []):
        return "green", ""
    b = row["backup"]
    then = on(b["model"], b["effort"]) or a
    name = lambda m: m.capitalize()
    if then not in bans.get(b["model"], []):
        return "gold", f"{name(row['model'])} banned on {a}: backup runs, on {then}."
    if b["model"] == row["model"]:
        return "red", f"Refused: {name(row['model'])} banned on {a}."
    return "red", f"Refused: {name(row['model'])} and {name(b['model'])} banned."


def chart_part(rows: dict, rule: dict, bans: dict) -> str:
    """System's chart: a card per group, a line per work, its model, effort and backup, and where it lands."""
    word = lambda m, e: f"{m.capitalize()} {'med' if e == 'medium' else e or 'default'}"
    shades = {f: shade for f, _, shade in offered()}
    groups = {}
    for work, r in rows.items():
        mark, why = lands(r, rule, bans)
        b = r["backup"]
        vals = "".join(
            f'<span class="pills" data-k="chart"><button type="button" class="val on{" b" if part == "backup" else ""}" '
            f'data-work="{page.esc(work)}" data-part="{part}" data-model="{page.esc(m)}" '
            f'data-effort="{page.esc(e)}" data-top="{page.esc(r["model"])} {page.esc(r["effort"])}" '
            f'style="--g:{shades.get(m, "var(--blue)")}" aria-expanded="false" '
            f'aria-label="{"Backup" if part == "backup" else "Runs"}: {page.esc(word(m, e))}">'
            f'{page.esc(word(m, e))}</button></span>'
            for part, m, e in (("runs", r["model"], r["effort"]), ("backup", b["model"], b["effort"])))
        said = f'<span class="why" style="--c:var(--{mark})">{page.esc(why)}</span>' if why else ""
        groups.setdefault(r["group"], []).append(
            f'<div class="ln"><span class="w" title="{page.esc(r["about"])}">{page.esc(work)}</span>{vals}'
            f'<span class="dot" role="img" aria-label="{mark}" style="--c:var(--{mark})"></span>{said}</div>')
    cards = "".join(
        f'<div class="grp"><div class="head"><span class="lbl">{page.esc(g)}</span>'
        f'<span class="lbl">runs</span><span class="lbl">backup</span></div>{"".join(lines)}</div>'
        for g, lines in groups.items())
    return section("Chart", cards, "chart")


def clock(epoch: int) -> str:
    """An instant on this Mac's clock: 14:20 today, Mon 18:00 on another day."""
    t = time.localtime(epoch)
    return time.strftime("%H:%M" if t[:3] == time.localtime()[:3] else "%a %H:%M", t)


# Each account's plan as ~/.claude-accounts.json holds it, when the shared
# usage reader names none.
PLANS = {a: accounts.ACCOUNTS[a]["plan"] for a in accounts.KNOWN}

# A window as the status line names it.
WINDOWS = {"five": "five_hour", "week": "seven_day"}


def usage(held: dict, zeroed: bool = True) -> dict:
    """Each account's two windows, its sessions, its read time and plan, by account."""
    live = registry.claude_records()
    now = time.time()
    out = {}
    for a in accounts.KNOWN:
        on = [nn for nn, r in held.items() if r.get("account") == a and registry.pid_of(r, live)]
        mine = accounts.shared_account(a)
        if mine:
            out[a] = {"read": int(mine.get("read") or 0), "on": on, "shared": True,
                      "plan": str(mine.get("plan") or PLANS.get(a, "")),
                      "no_five": bool((mine.get("five") or {}).get("none")),
                      **{k: (float((mine.get(k) or {}).get("pct") or 0), int((mine.get(k) or {}).get("reset") or 0))
                         for k in WINDOWS}}
            continue
        got = finish.limits(a)
        try:
            read = int(os.path.getmtime(os.path.join(finish.STATE, f"limits-{a}.json")))
        except OSError:
            read = 0
        out[a] = {"read": read, "on": on, "plan": PLANS.get(a, "")}
        for k, name in WINDOWS.items():
            w = got.get(name) if isinstance(got.get(name), dict) else {}
            reset = int(w.get("resets_at") or 0)
            out[a][k] = (float(w.get("used_percentage") or 0) if reset > (now if zeroed else 0) else 0.0, reset)
    return out


def defaults_part(name: str, level: str) -> str:
    """The default model and effort of every launch naming none, then the thresholds and rail."""
    family = models.family(name) or name
    line = lambda label, key, pills: f'<div class="order" id="{key}"><span class="lbl">{label}</span>{pills}</div>'
    return section("Defaults", '<div class="grp rule wide"><div class="lbl">New sessions</div>'
                   + line("Model", "model", views.launcher.pills("model", offered(), family))
                   + line("Effort", "effort", views.launcher.pills("effort", views.launcher.EFFORTS, level))
                   + '</div>' + views.handover.system_part() + RAIL_PART)


# The guard's findings, as memory-guard.py writes them: only when one opens,
# changes or closes, never on a clock. 1100 hears the file, so the system
# page draws again only then, and asks nothing on its own. No file is calm.
FINDINGS = os.path.join(serve.ROOT, ".claude", "state", "memory-guard", "findings.json")
# A button runs the guard's own act, on the Python launchd runs it on.
GUARD = ["/usr/bin/python3", os.path.join(HERE, "memory-guard.py")]

# Each level's dot, and the word a screen reader says for it. Stand-in, G3
# v1's.
LEVELS = {"warn": ("gold", "Warning"), "stop": ("red", "Stopped"), "hold": ("gold", "Frozen"),
          "slow": ("blue", "Slow"), "thawed": ("green", "Went on"), "unused": ("blue", "Unused")}


def clock_folder() -> str:
    """Where the clock's two watches keep their findings: beside the guard's folder, wherever that stands."""
    return os.path.join(os.path.dirname(os.path.dirname(FINDINGS)), "clock-watch")


# Rail size: the rail's own zoom, on this device, apart from the page's.
# Its −, + and percent wear a chart's zoom tools; system.js keeps its pick
# as rail-zoom, which home hears change, so the rail grows at once.
RAIL_PART = """<div class="grp"><div class="lbl">Rail</div>
<div class="set" id="rail"><span class="lbl">Size</span>
<button type="button" class="btn" data-z="-1" title="Shrink the rail" aria-label="Shrink the rail" onmousedown="event.preventDefault()">−</button>
<b class="pct"></b>
<button type="button" class="btn" data-z="1" title="Grow the rail" aria-label="Grow the rail" onmousedown="event.preventDefault()">+</button>
</div></div>
"""

def marks_part(stand: list) -> str:
    """My three marks, a card each, then the almanac's flow counts in a card of their own."""
    none = lambda n: "" if n else ' class="none"'

    def card(word: str, dot: str, n, words: str, facts: list, why: str = "") -> str:
        lines = "".join(f'<div class="fact"><span class="lbl">{page.esc(k)}</span><b{none(v)}>{page.esc(str(v))}</b></div>'
                        for k, v in facts)
        return (f'<div class="grp"><div class="name"><span class="lbl">{page.esc(word)}</span>{dot}</div>'
                f'<div class="fig"><b{none(n)}>{"–" if n is None else n}</b><span class="dim">{words}</span></div>'
                f'{lines}{f"<div>{page.esc(why)}</div>" if why else ""}</div>')

    cards = ""
    for r in stand:
        dot = (f'<span class="dot" role="img" aria-label="{page.esc(r["colour"])}" '
               f'style="--c:var(--{page.esc(r["colour"])})"></span>')
        cards += card(r["word"], dot, r["lacks"], "save behind" if r["lacks"] == 1 else "saves behind",
                      r["facts"], r["why"])
        if r["road"] == "almanac":
            cards += card("Almanac flows", "", roads.stale(), "stale",
                          [("Never checked", roads.stale("never")), ("Answers waiting", roads.waiting())])
    return section("State", cards)


def findings():
    """The guard's open findings in order, then the clock's: [] when calm, None when the guard's file cannot be read."""
    try:
        with open(FINDINGS) as f:
            got = json.load(f)
    except FileNotFoundError:
        got = {"findings": []}
    except (OSError, ValueError):
        return None
    found = got.get("findings") if isinstance(got, dict) else None
    return found + clock_watch.findings(clock_folder()) if isinstance(found, list) else None


def row(f: dict) -> str:
    """One finding: a dot, its line, its buttons, and a memory warning's idle sessions or a clock watch's lines."""
    colour, word = LEVELS.get(f["level"], ("grey", f["level"]))
    acts, ask = [], ""
    for b in f["buttons"]:
        verb = b["verb"]
        acts.append(f'<button type="button" class="btn{" go" if verb == "tell" else " gone" if verb == "end" else ""}"'
                    f' data-verb="{page.esc(verb)}"' + (f' title="{page.esc(b["note"])}"' if b.get("note") else "")
                    + f'>{page.esc(b["label"])}</button>')
        if verb == "end":
            again = b["again"]
            ask = (f'<span class="q" hidden>{page.esc(again["question"])}</span><span class="bs" hidden>'
                   f'<button type="button" class="btn gone" data-verb="end" data-sure>{page.esc(again["yes"])}</button>'
                   f'<button type="button" class="btn" data-back>{page.esc(again["no"])}</button></span>')
    return (f'<div class="row" id="f-{page.esc(f["id"])}" data-id="{page.esc(f["id"])}"><span class="t">'
            f'<span class="dot" role="img" aria-label="{page.esc(word)}" style="--c:var(--{colour})"></span>'
            f'{page.esc(f["line"])}</span><span class="bs">{"".join(acts)}</span>{ask}</div>'
            + "".join(f'<div class="idle">{page.esc(s["number"])} · {s["gb"]:.1f} GB · idle {s["idle"]} min</div>'
                      for s in f.get("sessions", []))
            + "".join(f'<div class="idle">{page.esc(line)}</div>' for line in f.get("lines", [])))


def memory_parts(found) -> tuple:
    """The bars under the head, and the last section. Calm draws neither; an unreadable file is said."""
    try:
        bars = "".join(f'<button type="button" class="mbar" data-to="f-{page.esc(f["id"])}" style="--c:var(--'
                       f'{LEVELS.get(f["level"], ("grey",))[0]})"><span>{page.esc(f["title"])}</span>'
                       '<span class="dim">Show below</span></button>' for f in found)
        rows = "".join(row(f) for f in found)
        if not rows:
            return "", ""
    except (KeyError, TypeError, AttributeError, ValueError):
        bars, rows = "", ('<p class="calm">The guard\'s findings cannot be read: '
                          '.claude/state/memory-guard/findings.json</p>')
    return ((f'<div class="bars">{bars}</div>' if bars else ""),
            f'<div class="lbl">{"Findings" if any(f"f-{name}" in bars for name in clock_watch.NAMES) else "Memory"}</div>'
            f'<div class="grp mem" id="mem">{rows}</div>')


def act(fid: str, verb: str, read=None):
    """A finding's button, pressed: the guard acts on that finding alone, and its line answers the press."""
    # iTerm2 takes up to a minute to turn its logging off, so that one runs beside; the findings file says how it went.
    try:
        f = next((f for f in (read or findings)() if f["id"] == fid), None)
        offered = f is not None and any(b["verb"] == verb for b in f["buttons"])
    except (KeyError, TypeError):
        return "The guard's findings cannot be read. Nothing was done."
    if f is None:
        return "This finding is already closed. Nothing was done."
    if not offered:
        return "This finding offers no such button. Nothing was done."
    clock = fid in clock_watch.NAMES
    asked = [sys.executable, os.path.join(HERE, f"{fid}-watch.py"), "act", verb] if clock else [*GUARD, "act", fid, verb]
    if verb == "wake":
        # A session takes up to a minute to open, so it opens beside; the finding then names it.
        threading.Thread(target=subprocess.run, args=(asked,), kwargs={"capture_output": True}, daemon=True).start()
        return serve.Said("Starting a session on it. It can take a minute.")
    if verb == "logging-off":
        threading.Thread(target=subprocess.run, args=(asked,), kwargs={"capture_output": True}, daemon=True).start()
        return serve.Said("Asked iTerm2 to turn its logging off. It can take a minute.")

    def guarded() -> str:
        try:
            r = subprocess.run(asked, capture_output=True, text=True, timeout=20)
        except subprocess.TimeoutExpired:
            return "The guard did not answer in 20 seconds."
        line = r.stdout.strip().splitlines()[-1:]
        if r.returncode == 0 and line:
            return serve.Said(line[0])
        return (r.stderr.strip().splitlines() or line or ["The guard said nothing."])[-1]
    return serve.Typing(guarded)


def whole() -> str:
    """Every section, in order."""
    held = registry.entries()
    titles = {nn: r.get("title", nn) for nn, r in held.items()}
    state, listening = looked()
    others = other(titles, listening)
    level = accounts.effort()
    chosen = accounts.model()
    # This project's ports first: those its port scheme could own. Every
    # other port folds into one line.
    mine = [o for o in others if ports.in_scheme(o[0])]
    rest = [o for o in others if not ports.in_scheme(o[0])]
    rows = lambda found: "".join(
        f'<div class="grp one"><a href="http://localhost:{p}" data-port="{p}" target="_blank"><b>{p}</b></a>'
        f'<span class="dim">{page.esc(proc)}</span>'
        + (f'<span>{page.esc(who)}</span>' if who[:2] in held and who.startswith(who[:2] + "-")
           else f'<span class="dim">{page.esc(who) or "–"}</span>') + '</div>'
        for p, proc, who in found)
    folded = (f'<details class="rest" id="rest"><summary class="dim">{page.count(len(rest), "more port")}, '
              f'not this project\'s</summary><div class="use">{rows(rest)}</div></details>' if rest else "")
    found = findings()
    bars, guard = memory_parts(found)
    checks = healthchecks.placed()
    rail = page.head("system")
    # The pickers wear the launch page's pills. System's own sizes come after.
    parts = (page.rules(views.launcher.CSS, ".pills") + SYSTEM_STYLE + bars
             + marks_part(roads.stand()) + defaults_part(chosen, level)
             + chart_part(chart.rows(), accounts.rule(), accounts.bans())
             + rule_part(accounts.rule(), accounts.bans())
             + f'<div class="lbl">Sites</div><div class="grp sites-card">{sites_part(state, *reached(), checks, fallen())}</div>'
             + checks_part(checks) + section(f"Other ports · {len(mine)}", rows(mine)) + folded
             + guard)
    # The chart's pickers: each model and effort, with its shade.
    data = json.dumps({"zooms": page.ZOOMS, "models": [[f, label, shade] for f, label, shade in offered()],
                       "efforts": [[e, shade] for e, _, shade in views.launcher.EFFORTS],
                       "ranks": {"models": list(chart.FAMILIES), "efforts": list(chart.EFFORTS)}}
                      ).replace("</", "<\\/")
    body = (live.watch() + parts + f'<script type="application/json" id="system">{data}</script>\n'
            f'<script src="{live.src("system.js")}"></script>\n')
    return page.render("00-system", [("", body)], rail, refresh=0)


# ---- the page on the contract --------------------------------------------------
#
# 1100 draws every part, whole(), and a change lands part by part:
# lib/live.py. Each instant goes as its epoch, and the page's own script,
# .claude/pages/scripts/system.js, says it on this Mac's clock, ticks how far it is,
# and reads a window 0 once its reset passed. It sends each press, and
# keeps the rail's size. Nothing reloads: a save lands, its file is heard,
# and the part it moves is put in place.

# outside(), band 00 and the other ports, read on a thread of its own, so
# no draw starts lsof, ps or pg_isready: lib/reader.py's Reader.
# sessions-dashboard.py serve starts each page tool's READERS.
OUTSIDE = reader.Reader(outside)
READERS = [OUTSIDE]


def looked() -> tuple:
    """outside(), as OUTSIDE last read it; with no reader running every port reads down."""
    if not OUTSIDE.started:
        return {**{p: False for p in PORTS}, **({ports.POSTGRES: False} if DATABASE else {})}, []
    return OUTSIDE.last()


# remote(), the tunnel and the deployed addresses, read each minute on a
# thread of its own. Until its first answer, a draw takes none: no dot
# reads down unasked.
REMOTE = reader.Reader(remote, every=60, blank=(None, {}))
READERS.append(REMOTE)


def reached() -> tuple:
    """remote(), as REMOTE last read it; with no reader running nothing is asked."""
    return REMOTE.last() if REMOTE.started else (None, {})


def address(href: str, up, place: str, port: int = 0, red: bool = False) -> str:
    """One address of a site, as a link: its dot, its address, and down when it is. `up` None is unread."""
    said = re.sub(r"^\w+://", "", href)
    return (f'<a class="port" href="{page.esc(href)}"' + (f' data-port="{port}"' if port else "")
            + f' target="_blank" title="{"up" if up else "down" if up is False else "not read yet"}">'
            f'<span class="lbl place">{place}</span>'
            f'<span class="dot" style="--c:var(--{"green" if up else "red" if red else "grey"})"></span>'
            f'<span class="nm">{page.esc(said)}</span>{"<span class=dim>down</span>" if up is False else ""}</a>')


# A Healthchecks.io state's dot: up green, late gold, down red, the rest grey.
STATE_DOTS = {"up": "green", "late": "gold", "down": "red"}


def check_cell(check: dict | None, error: str, read: int) -> str:
    """One check: a dot, its state, and how long ago its last ping came."""
    if error == "no key":
        return '<span class="hc dim">no key</span>'
    if not check:
        return ""
    if error:
        return (f'<span class="hc"><span class="dot" style="--c:var(--grey)"></span>'
                f'<span class="dim">unread · read {page.esc(clock(read)) if read else "never"}</span></span>')
    dot = STATE_DOTS.get(check["state"], "grey")
    since = f' · <span data-since="{int(check["last"])}"></span>' if check.get("last") else " · never pinged"
    return (f'<span class="hc"><span class="dot" role="img" aria-label="{page.esc(check["state"])}" '
            f'style="--c:var(--{dot})"></span>{page.esc(check["state"])}{since}</span>')


def fell_line(entry: dict) -> str:
    """A failed server's error line, and whether the band still restarts it."""
    tries = (f"Waits for a fix, after {page.count(entry['tries'], 'restart')}" if entry.get("waits")
             else f"Restarting, try {entry['tries'] + 1} of 3")
    return f'<div class="fell">{tries}: {page.esc(entry.get("line", ""))}</div>'


def sites_part(state: dict, tunnel, deployed: dict, checks: tuple = ({}, [], "never read", 0),
               fell: dict | None = None) -> str:
    """Every site, one row each, the database first: its addresses, its own Healthchecks.io check, and its failure."""
    names, held = project.SHARED["names"], project.DEPLOYED
    sites, others, error, read = checks
    rows = ""
    for label, group in [*([DATABASE] if DATABASE else []), *BAND]:
        for p, name in group:
            down = (fell or {}).get(p) if not state[p] else None
            site = label if name == label else f"{label} · {name}"
            shared = address(names[p], None if tunnel is None else tunnel and state[p], "Cloudflare") if p in names else ""
            out = address(held[p], deployed.get(p), "Deployed") if p in held else ""
            own = check_cell(sites.get(label), error, read) if name == "Backend" and label in healthchecks.SITES else ""
            own = f'<span class="check"><span class="lbl place">Healthchecks</span>{own}</span>' if own else ""
            rows += (f'<tr><th scope="row">{page.esc(site)}</th>'
                     f'<td>{address(f"http://localhost:{p}", state[p], "This Mac", p, bool(down))}'
                     f'{fell_line(down) if down else ""}</td>'
                     f'<td>{shared}</td><td>{out}</td><td>{own}</td></tr>')
    return ('<table class="sites" aria-label="Sites"><thead><tr><th class="lbl" scope="col">Site</th>'
            '<th class="lbl" scope="col">This Mac</th><th class="lbl" scope="col">Cloudflare</th>'
            '<th class="lbl" scope="col">Deployed</th><th class="lbl" scope="col">Healthchecks</th>'
            f'</tr></thead><tbody>{rows}</tbody></table>')


def checks_part(checks: tuple) -> str:
    """Every Healthchecks.io check matching no site, a card each; none or no key draws nothing."""
    _, others, error, read = checks
    if error == "no key" or not others:
        return ""
    return section("Other checks", "".join(
        f'<div class="grp one"><b>{page.esc(c["name"])}</b>{check_cell(c, error, read)}</div>' for c in others))


def drawn() -> str:
    """System on the contract: whole()."""
    return whole()


def files() -> list:
    """Every file and folder whose write can move System."""
    out = registry.watched(list(registry.entries()))
    out += [accounts.EFFORT, accounts.MODEL, accounts.RULE, accounts.BANS, chart.FILE, os.path.dirname(accounts.RULE),
            healthchecks.FILE, os.path.dirname(healthchecks.FILE),
            context.FILE, models.FILE, *roads.heard()]
    clock = clock_folder()
    out += [clock, *(clock_watch.path(name, clock) for name in clock_watch.NAMES)]
    return out + [os.path.dirname(FINDINGS), FINDINGS, os.path.dirname(FAILED), FAILED]


# What a press System takes none of answers.
NO_SUCH = "This page takes no such press. Nothing was done."


def pressed(form: dict):
    """A press posted to /system: a finding's button, act()."""
    if "act" not in form:
        return NO_SUCH
    return act((form.get("finding") or [""])[0], form["act"][0])


# The page's contract, lib/live.py's: its address, its draw, its files, the
# ports no file carries, and its take.
LIVE = live.Page("/system", drawn, files=files, looks=(looked, reached), take=pressed)


