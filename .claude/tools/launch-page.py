#!/usr/bin/env python3
"""launch-page.py — the page that starts sessions, drawn by 1100 at /p/launch/NN; imported, never run."""
# A launch runs as a program of its own, tools/launch.py page NN, so it keeps running while 1100 restarts.
# The launch file goes once no row is left, so it never holds up /9-stop.
# The cards never move: each keeps its place, pos, from the moment it arrived.
# My own page is /p/launch/00; no session is behind it, and its rows live in sessions/00/.

import json
import os
import re
import sys
import time
import traceback

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import accounts  # noqa: E402
import ais  # noqa: E402
import drive # noqa: E402
import iterm  # noqa: E402
import launch  # noqa: E402
import live  # noqa: E402
import models  # noqa: E402
import needs  # noqa: E402
import page  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import reader  # noqa: E402
import registry  # noqa: E402
import revision  # noqa: E402
import serve  # noqa: E402
# The page's file, and its launch, are lib/launch.py's: a launch runs as a
# program of its own, and a fire and the app door read the same file.
from launch import (AFTER, ALONE, FILE, KEYS, LAYOUTS, LOCK, MINE, MOVES, Locked, Unreadable,  # noqa: E402,F401
                    alone, follow, go, launcher, layout_matches, layout_spec, layouts, load,
                    logfile, mark, move_problems, moves, opening, path, put, read, save, scheduled,
                    shape_problems, standing, system, typed, unboot, whole)

# The row my own page waits with while it has none. A browser row on it is
# named 00-browser-K: a stand-in, never ruled.
BLANK = {"uid": 1, "name": "", "message": ""}

# (value, label, shade). One hue per group. A chosen pill is filled with
# its own shade. One account pill per account on this Mac: lib/accounts.py.
ACCOUNTS = [(a, f"claude-{a}", "#a8741c") for a in accounts.KNOWN]
# Each model family's shade, in the order its pill stands. A family
# Claude Code adds stands after them. Stand-in: its shade.
SHADES = {"opus": "#a66bff", "sonnet": "#9273ee", "fable": "#d65cff", "haiku": "#5a4a8c"}
NEW = "#7b5bd0"
EFFORTS = [("low", "low", "#1d5c55"), ("medium", "medium", "#1f857a"),
           ("high", "high", "#1db3a1"), ("xhigh", "xhigh", "#18d9c3"), ("max", "max", "#35ffe8")]


# The effort menu's shade, and the sign each menu wears. Claude's families, strongest first; a new one last.
EFFORT = "#1db3a1"
CHEVRON = ('<svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 6l5 5 5-5" fill="none" stroke="currentColor" '
           'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')
STRONGEST = ("fable", "opus", "sonnet", "haiku")


def rank(family: str) -> int:
    return STRONGEST.index(family) if family in STRONGEST else len(STRONGEST)


def companies() -> dict:
    """Each company a row may run on, by its word: its accounts, the one with most room, and what it offers."""
    room, out = ais.left(), {}
    for co in ais.COMPANIES:
        accts = []
        for w in ais.words(co):
            left, back = room.get(w, (None, 0))
            why = (time.strftime("Back %A %-d at %H:%M", time.localtime(back)) if left == 0 and back
                   else "Named only: starts only when pressed" if ais.named_only(w) else "")
            accts.append((w.removeprefix("claude-"), w if left is None else f"{w} · {left}% left", why, left != 0))
        out[co] = {"accounts": accts, "roomiest": ais.roomiest(co, room), **({} if co == "claude" else ais.offers(co))}
    return out


def offered() -> list:
    """The model pills: each family's newest model, as Claude Code's catalog holds it now."""
    rank = lambda fm: list(SHADES).index(fm[0]) if fm[0] in SHADES else len(SHADES)
    return [(m, models.name(m), SHADES.get(f, NEW)) for f, m in sorted(models.families(), key=rank)]


def pills(key: str, options: list, on: str, off: str = "") -> str:
    """One group of pills, drawn on the server for a page that borrows them: `on` picked, `off` disabling each."""
    return (f'<span class="pills" data-k="{key}">' + "".join(
        f'<button type="button" data-v="{page.esc(v)}" class="{"on" if v == on else ""}" '
        f'style="--g:{shade}"{off}>{page.esc(label)}</button>' for v, label, shade in options) + "</span>")

# The layout each page was drawn from, its starter pane and its open
# browsers, by session: a save places its rows against what I saw.
KEPT: dict = {}


# ---- the file: lib/launch.py's --------------------------------------------------

def resume(nn: str) -> None:
    """A fresh 1100 meets a launch left booting."""
    # While its program runs it is left alone: 1100 stopping never stopped it.
    # With none running, as when that program was killed, a new one picks it up.
    if not any(r.get("status") == "booting" for r in read(nn)):
        return
    fd = launch.claim(nn)
    if fd < 0:
        return
    try:
        launch.begin(nn, fd, resume=True)
    except Exception:
        traceback.print_exc()
        unboot(nn)


def free(nn: str, rows: list):
    """The numbers each of session NN's rows may take, as its launcher's own launch would."""
    taken = [r.get("n") for r in rows if not launch.browser(r)]
    return lambda row: launch.free(taken, by=launcher(nn), name=row.get("name", ""), draws=launch.drawer(row))


def placed(nn: str, rows: list, fresh: bool = False) -> None:
    """Fill and settle session NN's rows by lib/launch.py's one rule, against the layout its page was drawn from."""
    # A launch asks iTerm afresh, and so does a save no drawn page answers for, as after a restart.
    if fresh or nn not in KEPT:
        rec = registry.entries().get(nn) or {}
        wins = iterm.tree()
        KEPT[nn] = (wins, panes.pane(rec) if rec else "", launch.browsers_named(nn, wins))
    wins, starter, opened = KEPT[nn]
    launch.fill(rows, free(nn, rows), launch.home(wins, starter), opened, nn)
    launch.settle(rows, wins, starter)


# ---- launching: its run is lib/launch.py's ------------------------------------

def seen(nn: str) -> tuple:
    """Session NN's plan, the ids stopped and checked, and the pause points passed, as tools/needs.py reads them."""
    p = plans.plan(nn)
    if not p.get("stages"):
        return p, set(), set(), []
    stopped, checked = page.tool("needs").seen(nn, p)
    return p, stopped, checked, drive.read(nn).get("passed", [])


def ready(nn: str, rows: list) -> tuple:
    """The missions of ROWS a launch of session NN's page takes, in the plan's order, then how many seats its ten has free."""
    # None for a plan needs.py refuses, nor while its drive is paused, a mission added mid-drive included.
    if not any(r.get("mission") for r in rows) or drive.state(nn) == "paused":
        return [], 0
    p, stopped, checked, passed = seen(nn)
    if needs.faults(p, nn, stopped):
        return [], 0
    queued = {m.get("id") for s in p.get("stages", []) for m in s.get("missions", []) if m.get("queued")}
    back = revision.holds(nn, p)
    ids = [k for k in needs.ready(p, stopped, checked, passed) if k in queued and k not in back]
    name = next((r.get("name", "") for r in rows if r.get("mission") in ids), "")
    return ids, len(launch.free(by=launcher(nn), name=name)) if ids else 0


def folded(nn: str, rows: list) -> tuple:
    """The rows session NN's page shows as cards, then one line per stage still waiting on another."""
    # A row folds while a mission it needs has not stopped, checked.
    # A shown row placed beside a folded one is placed afresh. A scheduled page folds nothing.
    if scheduled(nn) or not any(r.get("mission") for r in rows):
        return rows, []
    p, stopped, checked, _ = seen(nn)
    order = [m.get("id") for s in p.get("stages", []) for m in s.get("missions", [])]
    held = {}
    for r in rows:
        k = r.get("mission")
        if k not in order or r.get("status") == "booting":
            continue
        ons = [e.get("on") for e in needs.of(plans.mission(nn, k)) if e.get("on") in order
               and not (needs.ruled(plans.mission(nn, e.get("on")), e) if "ruling" in e
                        else e.get("on") in stopped and e.get("on") in checked)]
        if ons:
            held[r["uid"]] = (launch.stage(r, p), {launch.stage({"mission": on}, p) for on in ons})
    if not held:
        return rows, []
    shown, gone = [r for r in rows if r["uid"] not in held], {f"r:{u}" for u in held}
    for r in shown:
        if isinstance(r.get("at"), dict) and r["at"].get("anchor") in gone:
            del r["at"]
    lines = []
    for letter in sorted({stage for stage, _ in held.values()}):
        on = sorted(set().union(*(ons for stage, ons in held.values() if stage == letter)))
        n = sum(1 for stage, _ in held.values() if stage == letter)
        lines.append(f"Stage {letter}: {n} mission{'' if n == 1 else 's'}, "
                     f"waits on stage{'' if len(on) == 1 else 's'} {' and '.join(on)}")
    return shown, lines


def takes(nn: str, rows: list) -> list:
    """The rows of ROWS a launch of session NN's page takes: lib/launch.py's going()."""
    return launch.going(rows, *ready(nn, rows))


def unlaunched(nn: str, rows: list) -> str:
    """Why a launch of session NN's page takes no row."""
    if any(r.get("mission") for r in rows) and drive.state(nn) == "paused":
        return (f"Session {nn}'s drive is paused, so no mission launches. "
                f"Send \"Resume the drive.\" to session {nn}. Its drive then launches each ready mission.")
    return "No row it names is on this page."


def waiting(nn: str, rows: list) -> str:
    """A scheduled page's words: the missions its rows wait on, and each an open revision holds back."""
    words = _waiting(nn, rows)
    back = [k for k in revision.holds(nn, seen(nn)[0]) if k in {r.get("mission") for r in rows}]
    return f"{words}; {' and '.join(back)} once the open revision closes" if back else words


def _waiting(nn: str, rows: list) -> str:
    p, stopped, checked, passed = seen(nn)
    mine = {r.get("mission") for r in rows if r.get("mission")}
    order = [m.get("id") for s in p.get("stages", []) for m in s.get("missions", [])]
    ons, paused = [], drive.state(nn) == "paused"
    for k in (k for k in order if k in mine):
        m = plans.mission(nn, k)
        paused |= any("pause point" in c for c in needs.waits(p, k, stopped, checked, passed))
        ons += [e.get("on") for e in needs.of(m)
                if e.get("on") in order and e.get("on") not in ons
                and not (e.get("on") in stopped and e.get("on") in checked)]
    ons.sort(key=order.index)
    named = " and ".join(ons) if len(ons) < 3 else ", ".join(ons[:-1]) + f" and {ons[-1]}"
    head = f"Launches once {named} {'stops' if len(ons) == 1 else 'stop'}, checked" if ons else ""
    if paused:
        return f"{head}, and you resume the drive" if head else "Launches once you resume the drive"
    return head or "Launches each mission once the missions it needs stopped, checked"


def faults(rows: list, going: list) -> list:
    """What stops the launching rows, lib/launch.py's lines, each naming its row by its place on the whole page."""
    # Only launching rows are weighed, so a row of a mission not ready, sharing a seat, stops nothing.
    # A line naming no row stops it too.
    at = [next(i for i, r in enumerate(rows, 1) if r is g) for g in going]
    place = lambda m: f"Row {at[int(m[1]) - 1]}:" if 0 < int(m[1]) <= len(at) else m[0]
    return [re.sub(r"^Row (\d+):", place, w) for w in launch.problems(going)]


def take_for(nn: str, banner: list, run=None):
    """The page's press, answered "" once saved, or launched, or its one refusal."""
    # A launch holds the page's lock from before its rows are marked booting, then `run` takes it
    # over with the launch: by default lib/launch.py's begin(), a program of its own.
    # A Launch naming rows as only launches those alone.
    def take(form: dict) -> str:
        get = lambda k: (form.get(k) or [""])[0]
        unread = "The page's rows could not be read, so nothing was saved."
        try:
            sent = json.loads(get("rows") or "[]")
            planned = json.loads(get(MOVES)) if get(MOVES) else moves(nn)
            shapes = json.loads(get(LAYOUTS)) if get(LAYOUTS) else layouts(nn)
            only = json.loads(get("only")) if get("only") else None
        except ValueError:
            return unread
        if not isinstance(planned, list) or not isinstance(shapes, list) or not isinstance(only, (list, type(None))):
            return unread
        # A launch whose program died leaves rows booting: a new one picks it up.
        if any(r.get("status") == "booting" for r in read(nn)) and not launch.running(nn):
            resume(nn)
            return "A launch is booting on this page, so nothing was saved."
        fd = -1
        with LOCK:
            try:
                whole(nn)
            except Unreadable:
                return "This page's file cannot be read, so nothing was saved."
            if any(r.get("status") == "booting" for r in load(nn)):
                return "A launch is booting on this page, so nothing was saved."
            rows = [{k: r[k] for k in KEYS if k in r} for r in sent if isinstance(r, dict)]
            # A row the session wrote after the page drew is one the page never
            # saw. It is kept, never overwritten.
            seen = set(json.loads(get("seen") or "[]"))
            on_file = load(nn)
            rows += [r for r in on_file if r["uid"] not in seen]
            # A page never clears a pill. A row sent without an account, model
            # or effort its file holds never saw it, as one saved while I typed.
            # One moved to another company's AI starts on that company's own.
            held = {r["uid"]: r for r in on_file}
            for r in rows:
                moved = ais.company(r) != ais.company(held.get(r.get("uid")))
                for k in () if moved else ("account", "model", "effort"):
                    if not r.get(k) and held.get(r.get("uid"), {}).get(k):
                        r[k] = held[r["uid"]][k]
            # A scheduled page launches only when its fire takes the key out.
            launching = get("act") == "launch" and not scheduled(nn)
            wrong = []
            # A refused launch's sentence stays until the next launch tries.
            if launching:
                banner[0] = ""
            placed(nn, rows, launching)
            if launching:
                # A team's page launches its ready missions alone, as many as
                # seats are free. Each takes its seat in its ten, past every
                # row naming no mission.
                going = takes(nn, [r for r in rows if only is None or r["uid"] in only])
                for r in going:
                    r.pop("status", None)
                launch.renumber(going, free(nn, [r for r in rows if not r.get("mission")]))
                if only is not None:  # no pane opens for a row left, so none is placed beside one
                    launch.settle(going, *KEPT[nn][:2])
                # My page sends its moves with its press. The app chat's holds none, and never applies mine.
                if only is not None and planned and not get(MOVES):
                    wrong = ["This page plans pane moves, which wait for its own Launch."]
                elif not going:
                    wrong = [unlaunched(nn, rows)]
                else:
                    wrong = (faults(rows, going) + move_problems(planned, going, KEPT[nn][0])
                             + shape_problems(planned, shapes, going, KEPT[nn][0]))
                # Each number is held before anything opens, so a launch
                # beside this one picks another. One held elsewhere stops all.
                held = []
                if not wrong:
                    fd = launch.claim(nn)
                    if fd < 0:
                        wrong = ["This page's last launch is still ending. Launch again in a moment."]
                if not wrong:
                    for r in going:
                        if launch.browser(r):
                            continue
                        if not registry.reserve(r["n"]):
                            wrong = [f"{r['n']} is held by another launch."]
                            break
                        held.append(r["n"])
                if wrong:
                    for n in held:
                        registry.release(n)
                    if fd >= 0:
                        os.close(fd)
                    banner[0] = "Nothing launched. " + " ".join(wrong)
                    launching = False
                else:
                    for r in going:
                        r["status"] = "booting"
            save(nn, rows, planned, shapes)
        if launching:
            try:
                (run or launch.begin)(nn, fd)
            except Exception:
                traceback.print_exc()
                unboot(nn, "its launch could not start")
        return banner[0] if wrong else ""
    return take


# ---- the page ---------------------------------------------------------------

CSS = "<style>\n" + page.shared("launch.css") + "</style>"

# The launch page's own. The handover page borrows CSS, never this.
PHONE = "<style>\n" + page.shared("launch-phone.css") + "</style>"


def arrange() -> tuple:
    """iTerm's windows and split trees, each pane named by its session, and each running session's number by its pane."""
    records, numbers = registry.entries(), panes.numbers(panes.FRESH)
    held = {at: (k, records.get(k) or {}) for at, k in numbers.items()}

    def mark(n):
        if "split" in n:
            for c in n["children"]:
                mark(c)
            return
        number, rec = held.get(n["pane"], ("", {}))
        label = rec.get("title", "") if number else n.get("name", "")
        if number and label.startswith(number + "-"):
            label = label[len(number) + 1:]
        n.update(number=number, label=label.strip())

    wins = iterm.tree()
    for w in wins:
        for t in w["tabs"]:
            mark(t["root"])
    return wins, numbers


# ---- the page on the contract --------------------------------------------------
#
# 1100 draws every row itself, so a change lands part by part:
# lib/live.py. The page's own script, .claude/pages/scripts/launch.js, draws what
# needs the browser's measure: the map, each row's lands line, the row I
# picked. It saves each change and sends each press.

# iTerm's layout and each session's pane, read on a thread of their own, so
# no draw starts a program: lib/reader.py's Reader. sessions-dashboard.py
# serve starts each page tool's READERS. Until it does, the first draw in a
# server, one whose pane refresher runs, starts it.
ARRANGED = reader.Reader(arrange)
READERS = [ARRANGED]


def arranged() -> tuple:
    """(layout, numbers by pane), as last read. A tool run alone reads now."""
    if panes.REFRESHING[0]:
        ARRANGED.start()
    return ARRANGED.last() or ([], {})


# Each launch page's banner on the contract: the one sentence a refused
# launch leaves, kept until the next launch tries, or its rows are gone.
REFUSALS: dict = {}

PLACE = "#60a5fa"
DRIVE = "#ff6b8b"
# Each relation pill: its row key, launch.RELATIONS's, and its word on the page.
RELATED = tuple(zip(launch.RELATIONS, ("advised by", "driven by", "followed by")))
UNREAD = "This page's file cannot be read. Nothing on it shows, and nothing is written over it."


def refusal(nn: str) -> list:
    if not read(nn):
        REFUSALS.pop(nn, None)
    return REFUSALS.setdefault(nn, [""])


def said(x) -> str:
    """A value as the browser's String() says it, escaped: none says nothing."""
    return page.esc("" if x is None else "true" if x is True else "false" if x is False else str(x))


def news(keys) -> list:
    """The new windows or tabs rows open, N1, N2…, in their order."""
    num = lambda k: int(k[1:]) if k[1:].isdigit() else 0
    return sorted({k for k in keys if isinstance(k, str) and k[:1] == "N"}, key=num)


def rows_part(d: dict) -> str:
    """Every row, in the order the cards stand: pos."""
    # What needs the browser's measure stays empty for the page's script: each lands line, and the row I picked.
    rows, wins, busy, plan = d["rows"], d["layout"], d["busy"], plans.plan(d["nn"])
    off = " disabled" if busy else ""
    web = launch.browser
    live_win = lambda k: next((w for w in wins if f"L:{w['window']}" == k), None)
    index = lambda xs, x: xs.index(x) if x in xs else -1

    def tabs_of(win: str) -> list:
        w = live_win(win)
        return ([f"L:{t['tab']}" for t in w["tabs"]] if w else []) + news(r.get("tab") for r in rows if r.get("win") == win)

    def win_label(k: str) -> str:
        w = live_win(k)
        return (f"window {wins.index(w) + 1}" if w
                else f"window {len(wins) + index(news(r.get('win') for r in rows), k) + 1} · new")

    def tab_label(win: str, k: str) -> str:
        w = live_win(win)
        t = next((t for t in w["tabs"] if f"L:{t['tab']}" == k), None) if w else None
        if t:
            return f"tab {w['tabs'].index(t) + 1}"
        return f"tab {(len(w['tabs']) if w else 0) + index(news(r.get('tab') for r in rows if r.get('win') == win), k) + 1} · new"

    def menu(word: str, cls: str, shade: str, attr: str, options: list, on: str) -> str:
        """One choice of a row: its word, then a menu; `attr` is the data- name a press reads."""
        if not options:
            return ""
        shown = next((label for v, label, _, _ in options if v == on), on)
        each = "".join(f'<button type="button" class="{"on" if v == on else ""}"{"" if can and not busy else " disabled"}'
                       + (f' title="{page.esc(tip)}"' if tip else "")
                       + f' {attr}="{page.esc(v)}">{page.esc(label)}</button>' for v, label, tip, can in options)
        return (f'<span class="grp"><span class="lbl {cls}">{word}</span><details class="drop" style="--g:{shade}">'
                f'<summary><span class="now">{page.esc(shown)}</span>{CHEVRON}</summary>'
                f'<span class="drop-menu">{each}</span></details></span>')

    def choices(i: int) -> str:
        """A session row's AI, then that company's accounts, models and efforts."""
        r, co = rows[i], launch.outside(rows[i]) or "claude"
        a, shade = d["ais"][co], lambda options: options[0][2]
        alone = bool(r.get("mission") or r.get("clone"))
        named = {v: label for v, label, _ in d["models"]}
        held = lambda key, now: now if r.get(key) in (None, "") else str(r[key])
        if co == "claude":
            turned, model = turn(i), held("model", d["system"]["model"])
            account, key = held("account", turned), "account"
            model = d["families"].get(model, model)
            effort, efforts = held("effort", d["system"]["effort"]), [e for e, *_ in d["efforts"]]
            models_ = sorted(named.items(), key=lambda m: rank(d["kin"].get(m[0], "")))
            tip = "The account set on 1100/system: its rule's, else its order's next"
        else:
            turned, key, model = a["roomiest"], "ai", held("model", a["model"])
            account = r["ai"] if r["ai"] != co else turned
            models_ = [(m, name) for m, name, _ in a["models"]]
            efforts = next((e for m, _, e in a["models"] if m == model), [])
            effort, tip = held("effort", a["effort"]), "It has the most room"
        acct, worst = d["accounts"][0][2], lambda e: -efforts.index(e)
        return (menu("AI", "acct", acct, 'data-pill="company" data-v',
                     [(c, ais.COMPANIES[c], "", c == "claude" or not alone) for c in ais.COMPANIES if d["ais"][c]["accounts"]],
                     co)
                + menu("account", "acct", acct, f'data-pill="{key}" data-v',
                       [(v, label, why or (tip if v == turned else ""), can) for v, label, why, can in a["accounts"]], account)
                + menu("model", "model", shade(d["models"]), 'data-pill="model" data-v',
                       [(v, label, "", True) for v, label in models_], model)
                + menu("effort", "effort", EFFORT, 'data-pill="effort" data-v',
                       [(e, e, "", True) for e in sorted(efforts, key=worst)], effort))

    def ruled(r: dict) -> str:
        """The account my rule gives a row's model and effort, its own or System's, or ""."""
        name = r.get("model") or d["system"]["model"]
        return d["rule"].get(d["kin"].get(name, name), {}).get(r.get("effort") or d["system"]["effort"], "")

    def turn(i: int) -> str:
        if got := ruled(rows[i]):
            return got
        k = sum(1 for r in rows[:i] if not web(r) and not r.get("account") and not ruled(r))
        o = d["order"].get("order") or []
        return o[(d["order"].get("next", 0) + k) % len(o)] if o else d["fallback"]

    def place_pills(r: dict) -> str:
        win = r.get("win")
        ws = [(k, win_label(k), "", True) for k in [f"L:{w['window']}" for w in wins] + news(s.get("win") for s in rows)]
        ts = [(k, tab_label(win, k), "", True) for k in tabs_of(win)]
        still = " disabled" if busy or not r.get("at") else ""
        pad = "".join(f'<button{still} data-d="{d_}">{a}</button>'
                      for d_, a in (("left", "←"), ("up", "↑"), ("down", "↓"), ("right", "→")))
        return (menu("window", "place", PLACE, "data-win", [*ws, ("", "+ new window", "", True)], win or "")
                + menu("tab", "place", PLACE, "data-tab", [*ts, ("", "+ new tab", "", True)], r.get("tab") or "")
                + f'<span class="grp move"><span class="lbl place">move</span><span class="pad">{pad}</span></span>')

    def card(i: int) -> str:
        r, u = rows[i], said(rows[i]["uid"])
        failed = str(r.get("status") or "").startswith("failed")
        cls = " busy" if r.get("status") == "booting" else " failed" if failed else ""
        state = "booting…" if r.get("status") == "booting" else str(r["status"]) if failed else ""
        tail = (f'<span class="lbl">lands</span><span class="lands"></span><span class="state">{page.esc(state)}</span>'
                + (f'<button class="pick on"{off} aria-pressed="true" data-pick="">✓ Picked</button>' if d["picks"] else "")
                + f'<button class="x"{off} title="remove this row" data-drop="">×</button>')
        box = lambda cls_, f, name: (f'<input class="{cls_}" type="text" id="{name}-{u}" data-f="{f}" '
                                     f'value="{said(r.get(f))}"{off}')
        head = f'<div class="row{cls}" id="row-{u}" data-uid="{u}"><div class="line">'
        if web(r):
            return (head + '<span class="grp"><span class="lbl place">browser site</span>'
                    + box("site", "site", "site") + ' placeholder="3000, or any address"></span>'
                    + box("words", "name", "name") + ">" + tail + "</div>"
                    + f'<div class="line" style="margin:4px 0 0">{place_pills(r)}</div></div>')
        # A mission's row shows its id, never a number: its seat is given
        # at launch.
        num = (f'<input class="num" type="text" id="n-{u}" value="{page.esc(str(r["mission"]))}" readonly '
               'title="Its seat is given at launch">' if r.get("mission")
               else box("num", "n", "n") + ">")
        return (head + num + box("words", "name", "name") + ">" + tail + "</div>"
                + f'<textarea id="msg-{u}" data-f="message"{off} placeholder="The first message it receives.">'
                + said(r.get("message")) + "</textarea>"
                + '<div class="line" style="margin:4px 0 0">'
                + choices(i) + place_pills(r)
                + ("" if launch.outside(r) else
                   '<span class="grp"><span class="lbl drive">drive</span><span class="pills">'
                   f'<button class="{"on" if r.get("drive") else ""}" style="--g:{DRIVE}"{off} '
                   'title="It takes the work to its end, then stops itself" data-pill="drive">drive itself</button>'
                   '</span></span>'
                   + "".join(menu(word, "drive", DRIVE, f'data-pill="{key}" data-v',
                                  [("", "no one", "", True), *((n, f"{n} · {t}", "", True) for n, t in d["running"])],
                                  str(r.get(key) or ""))
                             for key, word in RELATED))
                + (f'<span class="grp"><span class="lbl drive">clone of {page.esc(str(r["clone"]))}</span></span>'
                   if r.get("clone") else "")
                + (f'<span class="grp"><span class="lbl drive">mission {page.esc(str(r["mission"]))}, '
                   f'stage {page.esc(launch.stage(r, plan))}</span></span>' if r.get("mission") else "")
                + '</div></div>')

    pos = lambda i: rows[i].get("pos") if isinstance(rows[i].get("pos"), (int, float)) else 0
    order = sorted(range(len(rows)), key=pos)
    folds = "".join(f'<p class="fold">{page.esc(x)}</p>' for x in d.get("folds") or [])
    return ("".join(map(card, order)) if rows else "" if folds else '<div class="empty"><p>No row waits</p></div>') + folds


def drawn(nn: str) -> str:
    """Session NN's launch page, every row drawn, 00 being my own; a draw never writes."""
    # A row the session wrote with no uid shows with the one its first save gives it.
    mine = nn == MINE
    rec = registry.entries().get(nn) or {}
    try:
        whole(nn)
        unread = False
    except Unreadable:
        unread = True
    rows = [] if unread else read(nn)
    launch.numbered(rows)
    if mine and not rows and not unread:
        rows = [dict(BLANK)]
    wins, numbers = arranged()
    starter = next((p for p, n in numbers.items() if n == nn), rec.get("pane", "")) if rec else ""
    KEPT[nn] = (wins, starter, launch.browsers_named(nn, wins))
    busy = any(r.get("status") == "booting" for r in rows)
    # Every row launches by the file; the page shows a waiting stage as one line.
    every, (rows, folds) = rows, folded(nn, rows)
    if not busy:
        placed(nn, rows)
    after, banner = scheduled(nn), refusal(nn)
    data = {"layout": wins, "rows": rows, "folds": folds, "moves": moves(nn), "starter": starter, "accounts": ACCOUNTS,
            "order": accounts.read(), "fallback": accounts.FALLBACK, "nn": nn, "system": launch.default(),
            "ais": companies(), "models": offered(),
            "relations": launch.RELATIONS,
            "running": [(n, str(e.get("title") or "").removeprefix(f"{n}-")) for n, e in sorted(registry.entries().items())], "families": dict(models.families()), "efforts": EFFORTS, "after": after,
            # A plan's page launches its ready missions, and a scheduled one at its fire: neither is picked from.
            "picks": not after and not any(r.get("mission") for r in every),
            # My account rule, and each model's family: a family, its newest model, and any model a row names.
            "rule": accounts.rule(),
            "kin": {**{f: f for f, _ in models.families()}, **{m: f for f, m in models.families()},
                    **{str(r["model"]): models.family(str(r["model"])) or str(r["model"])
                       for r in rows if r.get("model")}}}
    count = lambda k, word: f"{k} {word}{'' if k == 1 else 's'}" if k else ""
    # A team's page launches its ready missions alone: the button counts
    # them. Scheduled, it counts every row waiting, and names what they wait on.
    going = takes(nn, every)
    sessions = sum(1 for r in going if not launch.browser(r))
    first = any(r.get("mission") for r in going)
    data["waits"] = waiting(nn, rows) if after else ""
    tip = (data["waits"] if after
           else ", ".join(x for x in (count(sessions, "session"), count(len(going) - sessions, "browser")) if x)
           + (", the ready missions'" if first else ""))
    body = (live.watch(rec.get("session_id", "")) + CSS + PHONE
            + (f'<div class="banner">{page.esc(UNREAD)}</div>' if unread else "")
            + (f'<div class="banner">{page.esc(banner[0])}</div>' if banner[0] else "")
            + '<div class="banner" id="save-error" hidden>Changes could not be saved. '
              '<button type="button" id="retry">Retry save</button></div>'
            + '<div class="banner" id="launch-error" hidden>Launch could not be confirmed. '
              'Check your sessions before trying again.</div>'
            + '<div class="preview"><h2>Where sessions will land</h2><div id="map"></div></div>'
            + '<h2>Rows</h2><div id="rows">'
            + live.part("The rows", rows_part, {**data, "busy": busy}) + '</div>\n'
            + '<script type="application/json" id="launch-data">' + json.dumps(data).replace("</", "<\\/")
            + '</script>\n'
            + page.TABS + f'<script src="{live.src("launch.js")}"></script>\n')
    # The top rail holds the family and the session that brought me,
    # then the three buttons together. Nothing else. There is no left rail.
    # My own page has no session to name.
    off = " disabled" if busy else ""
    rail = page.head("launch", "" if mine else plans.label(nn), "",
                     f'<span class="group"><button class="minor" id="add"{off}>+ session</button>'
                     f'<button class="minor" id="addweb"{off}>+ browser</button>'
                     f'<button id="launch"{" disabled" if busy or not rows or after else ""} title="{page.esc(tip)}">'
                     + ("Launching…" if busy else f"Schedule · {len(rows)}" if after else f"Launch · {len(going)}")
                     + "</button></span>")
    return page.render("launch" if mine else f"{nn}-launch", [("", body)], rail, refresh=0)


def files(nn: str) -> list:
    """Every file whose write can move session NN's page; its own file is named by its folder, which may come later."""
    out = registry.watched([nn]) + [path(nn)]
    out += [os.path.join(registry.folder(n), registry.RECORD) for n in registry.entries()]
    return out + [accounts.FILE, accounts.RULE, os.path.dirname(accounts.RULE), accounts.MODEL, accounts.EFFORT,
                  models.FILE]


def pressed(nn: str, form: dict) -> str:
    """A press on the page on the contract: a save, or a Launch; any other act is refused."""
    # Its own name is not take: tools/app-door-test.py reads the first take here as the page's.
    if (form.get("act") or [""])[0] not in ("save", "launch"):
        return "This page takes no such press. Nothing was saved."
    return take_for(nn, refusal(nn))(form) or ""


# The page's contract, lib/live.py's: its address, its draw, its files, the
# layout no file carries, and its take.
LIVE = live.Page(serve.address("launch", r"(\d{2})"), drawn, files=files, looks=(arranged,), take=pressed)
