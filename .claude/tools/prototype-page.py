#!/usr/bin/env python3
"""prototype-page.py — the page 4-prototype draws, beside the prototypes app, 1400."""

import argparse
import base64
import fcntl
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
from collections import Counter
from pathlib import Path

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import ais  # noqa: E402
import live  # noqa: E402
import page  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import ports  # noqa: E402
import prototype_ask  # noqa: E402
import prototype_asked  # noqa: E402
import prototype_shown  # noqa: E402
import prototypes  # noqa: E402
import reader  # noqa: E402
import registry  # noqa: E402
import sent  # noqa: E402
import serve  # noqa: E402
import stylesheet  # noqa: E402
from flow_paths import pages, walk  # noqa: E402
from prototypes import APP, BASE, LOCK_IN, MY_LOOK, PORT, ROUTES, SUBJECT, TAKEN, generations, looks, shelf, stamped, subject_file  # noqa: E402

SIZES = prototypes.SIZES

def at(route: str) -> str:
    return BASE.rstrip("/") + route

def load(path: str) -> dict:
    return registry.loaded(path) or {}

def source(v: dict) -> str:
    g, _, n = (v.get("from") or "").partition("/")
    return f"G{page.esc(g)} · {page.esc(n)}" if g and n else ""

# Point's mark: a crosshair.
POINT = ('<svg viewBox="0 0 14 14" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" '
         'stroke-linecap="round"><circle cx="7" cy="7" r="4.2"/><path d="M7 .8v3M7 10.2v3M.8 7h3M10.2 7h3"/></svg>')

def toggle(tid: str, side: str, word: str, bare: bool = False) -> str:
    bar = ('x="1" y="8" width="14" height="5"' if side == "b"
           else f'x="{1 if side == "l" else 10}" y="1" width="5" height="12"')
    return (f'<button class="pp-tog on{" bare" if bare else ""}" id="{tid}" aria-pressed="true" '
            f'aria-label="{word}" title="Close {word}">'
            f'<svg viewBox="0 0 16 14" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.4">'
            f'<rect x="1" y="1" width="14" height="12" rx="2"/><rect class="side" {bar} rx="1"/>'
            f'</svg>{"" if bare else word}</button>')

# The checkpoints of the Screenshots tab's Zoom menu, in percent: walk-shots-page.py borrows this page's controls.
ZOOMS = range(25, 201, 25)
LAYOUTS = [("row", "Row", "side by side; each size its own row"),
           ("column", "Column", "one above another; the stage scrolls down"),
           ("grid", "Grid", "two across, wrapping")]

def menu(key: str, now: str, rows: str, *, pick=False, rows_at="") -> str:
    name = f'{key}-sw' if pick else key
    label = 'class="pp-now"' if pick else f'id="{key}-now"'
    if pick:
        rows = f'<span id="{rows_at or key}">{rows}</span>'
    return (f'<details class="pp-size{" pp-pick" if pick else ""}" id="{name}"><summary>'
            f'<span class="lab">{key.title()} · </span><span {label}>{now}</span></summary>'
            f'<div class="pp-size-list">{rows}</div></details>')

def frame_menus() -> str:
    def options(key, rows):
        return "".join(f'<button data-{key}="{v}"><span class="tick"></span>{name}'
                       f'<span class="dim">{detail}</span></button>' for v, name, detail in rows)
    sizes = [(s["key"], page.esc(s["name"]), f'{s["w"]} × {s["h"]}') for s in SIZES]
    return (menu("size", SIZES[0]["name"], options("size", sizes))
            + menu("layout", LAYOUTS[0][1], options("layout", LAYOUTS)))

def choice(key: str, *names: str, now: int = 0, rows_at: str = "") -> str:
    on = ' class="on"'
    rows = "".join(f'<button data-v="{name}"{on if i == now else ""}><span class="tick"></span>{name}</button>'
                   for i, name in enumerate(names))
    return menu(key, names[now] if names else "", rows, pick=True, rows_at=rows_at)

# What the gallery shows, by its dropdown: the variation in view's looks first, as one fix shows.
GALLERY_SHOWS = ("Hidden", "This variation", "All variations")

# The prototype page's own look, and the launch page's pills and pad, which
# its choices wear: page.rules reads one look another page wears.
STYLE = ("<style>\n" + page.shared("prototype.css") + "</style>\n"
         + page.rules(page.shared("launch.css"), ".pills") + "\n" + page.rules(page.shared("launch.css"), ".pad") + "\n")
STUDIO_STYLE = "<style>\n" + page.shared("studio.css") + "</style>\n"

# My values, read live at each draw: the colours, the eight text sizes, the
# unit and the radii from tokens.css; the steps and weights the web
# console's styles already use, since tokens.css saves none.
TOKENS = os.path.join(registry.ROOT, "code", "tokens", "tokens.css")
CONSOLE = os.path.join(registry.ROOT, "code", "web-console", "frontend", "src", "base", "styles.css")

def values() -> dict:
    try:
        text = Path(TOKENS).read_text()
        styles = "\n".join(Path(p).read_text() for p in stylesheet.files(CONSOLE))
    except OSError:
        return {}
    light = text[text.find(":root {"):text.find("@media screen")]
    decls = [(n, re.sub(r"\s+", " ", re.sub(r"/\*.*?\*/", "", v, flags=re.S)).strip())
             for n, v in re.findall(r"--([a-z0-9-]+):\s*([^;]+);", light)]
    colours = []
    for n, v in decls:
        ref = re.fullmatch(r"var\(--([a-z0-9-]+)\)", v)
        if re.match(r"(#|rgb|color-mix)", v) or (ref and any(c == ref.group(1) for c, _ in colours)):
            colours.append((n, v))
    unit = int(next((v for n, v in decls if n == "space"), "4px").rstrip("px") or 4)
    spaces = re.findall(r"calc\(var\(--space\) \* ([0-9.]+)\)", styles)
    steps = Counter({0: 0})
    steps.update(px for m in spaces if (px := round(float(m) * unit)) <= 64)
    weights = Counter(re.findall(r"font-weight:\s*([0-9]{3})", styles))
    return {"colours": colours, "unit": unit,
            # Max width's choices: my named columns, as column-content.
            "columns": [(n, v) for n, v in decls if n.startswith("column-")],
            "sizes": [(n[5:], v) for n, v in decls if n.startswith("type-")],
            "radii": [("none", "0px")] + [(n, v) for n, v in decls if n.startswith("radius")],
            "steps": sorted(steps.items()), "weights": sorted(weights.items())}

PICK = re.compile(r"(\d+)/(v\d+)")
# One group's pick: its name, then the look's number. No number, the group is open.
GROUP = re.compile(r"([A-Za-z0-9]+):(\d+(?:\.\d+)?)?")
# What Send types into: a session at its prompt, or working, whose pane
# queues the line. At a dialog, or gone, page.typable says why not.
OK = ("idle", "shell", "busy")

def drew(v: dict, holder: str, held: dict) -> dict:
    by, n = str(v.get("by") or ""), str(v.get("session") or "")
    # One naming no session is the holder's, unless it names another company, which then shows alone.
    if not n and by in ("", ais.COMPANIES["claude"]):
        n = holder
    co = by.lower() if by else ais.company(held.get(n))
    return {"n": n, "co": co if co in ais.COMPANIES else "", "by": ais.COMPANIES.get(co, by)}

def heard_messages(text: str):
    """My messages as the page posts them, each {to, from, words}, or None when they are not that."""
    try:
        got = json.loads(text or "[]")
        fine = all(m["to"] and m["words"].strip() and all(re.fullmatch(r"\d{2}", n) for n in m["to"])
                   and all(PICK.fullmatch(k) for k in m["from"]) for m in got)
    except (ValueError, KeyError, TypeError, AttributeError):
        return None
    return got if fine else None

def artists(subject: str, k: str, holder: str) -> dict:
    g = k.partition("/")[0]
    found = load(os.path.join(APP, subject, f"g{g}.json")).get("variations") or []
    held = registry.entries()
    return {f"{g}/{v['id']}": drew(v, holder, held)["n"] for v in found if isinstance(v, dict) and v.get("id")}

def own(subject: str, view: str, n: str, holder: str) -> str:
    mine = [k for k, by in artists(subject, view, holder).items() if by == n]
    return view if view in mine or not mine else mine[0]

def drawer(subject: str, k: str, holder: str) -> str:
    return artists(subject, k, holder).get(k, "")

def closed(missed: dict) -> list:
    return [n for n, why in missed.items() if why in (page.left(n), page.gone(n)) or why.startswith("There is no ")]

def successor(subject: str, shut: list) -> dict:
    """The launch row of the AI taking over from closed sessions, its number held; {} when none can."""
    # The one with most room, never Claude, never my co-founder's. The closed ones stay closed.
    word = ais.takes_over()
    row = prototype_ask.seat(subject) if word else {}
    return {**row, "ai": word, "for": shut} if row else {}

def building(subject: str, pick: str):
    """My lock-in of a prototype drawn from my own words: one fresh Claude session builds PICK, whoever drew it."""
    # My words may name its builder before I lock: prototype.py build keeps it. Gone since, a fresh one starts.
    n = prototype_asked.asked(subject).get("builds", "")
    gone, _, pane = page.typable(n, OK) if n else ("nobody", {}, "")
    if not gone:
        return serve.Typing(lambda: "" if panes.say(pane, prototype_ask.to_build(subject, pick, n)) else page.gone(n))
    row, why = prototype_ask.builder(subject, pick)
    if why:
        return why

    def typed():
        if why := prototype_ask.built(subject, row):
            return f"Nobody builds it yet: {why}"
        return serve.Said(json.dumps({"missed": [], "said": f"Session {row['n']}, a fresh Claude, builds it."}))
    return serve.Typing(typed)

def alone_at(subject: str, nn: str = "") -> str:
    """Where one prototype opens alone, its words going to session NN, when one draws it."""
    return f"{BASE}?{urllib.parse.urlencode({'subject': subject, **({'session': nn} if nn else {})})}"

def drawing() -> list:
    """Each prototype a session draws now."""
    held = registry.entries()
    return [{"subject": subject, "number": nn, "title": held[nn].get("title", nn), "draws": nn, **prototypes.rounds(subject)}
            for nn in held if (subject := prototypes.on_hub(nn))]

def closed_line(shut: list) -> str:
    return f"{' and '.join(shut)} {'is' if len(shut) == 1 else 'are'} closed"

def unreached(missed: dict) -> str:
    shut = closed(missed)
    said = [f"{closed_line(shut)}: press + to pick another."] if shut else []
    return " ".join(said + [why for n, why in missed.items() if n not in shut])

def first(form, key, fallback=""):
    return (form.get(key) or [fallback])[0]

def take(nn: str, subject: str, form: dict):
    # A pick with groups reads `g1/v1 · A: look 1 · B: look 2`, and goes once every group has its look. With no
    # message it goes to NN, the holding session, alone, and locks in. Else my words follow, after a dash, then the
    # drawings they start from. They go straight to who draws: the round is claimed here, once, and one session
    # alone draws it whole, where several each draw the variation their line names. The holder hears none of it
    # until a lock-in. Words for a closed session start another AI, which takes them, successor()'s.
    get = lambda k: first(form, k).strip()
    pick, messages = get("pick"), heard_messages(get("messages"))
    view = get("view") or pick
    if any(k and not PICK.fullmatch(k) for k in (pick, view)):
        return "That pick names no variation. Nothing was typed."
    if messages is None or (messages and not view):
        return "A message names no session, no drawing or no words. Nothing was typed."
    if not pick and not messages:
        return ""
    line = f"g{pick}" if pick else ""
    choices = pick and get("looks")
    for part in choices.split(",") if choices else []:
        if not (match := GROUP.fullmatch(part)):
            return "That pick names a group no variation holds. Nothing was typed."
        group, look = match.groups()
        if not look:
            return f"Group {group} has no look picked. Nothing was typed."
        line += f" · {group}: look {look}"
    # Drawn from my own words: its drawer holds it, and nobody stands behind.
    alone = bool(prototype_asked.asked(subject))
    if alone and not messages:
        return building(subject, line)
    into, missed = {}, {}
    for n in sorted({n for m in messages for n in m["to"]}) or [nn]:
        why, _, pane = page.typable(n, OK)
        if why:
            missed[n] = why
        else:
            into[n] = pane
    here = bool(subject) and os.path.isdir(os.path.join(APP, subject))
    shut = closed(missed) if here else []
    if shut and not messages:
        # A pick locked in from a closed session's tab goes to who drew it, still running, else to a fresh AI.
        n = drawer(subject, pick, nn)
        why, _, pane = page.typable(n, OK) if n and n != nn else ("closed", {}, "")
        if not why:
            into, missed, shut = {n: pane}, {}, []
    fresh = successor(subject, shut) if shut else {}
    if not into and not fresh:
        return unreached(missed) if messages else missed[nn]
    if messages:
        shared = alone or list(into) != [nn] or bool(fresh)
        if shared and not here:
            return "This prototype is gone. Nothing was typed."
        lone = len(into) + bool(fresh) == 1
        g = page.tool("prototype").claim(subject, (*into, fresh.get("n", ""))[0] if lone else "") if shared else 0
        lines = {n: told(n, 0 if lone else i, g, nn, subject, view, pick, line, [m for m in messages if n in m["to"]])
                 for i, n in enumerate(into, 1)}
        if fresh:
            mine = [m for m in messages if set(m["to"]) & set(shut)]
            fresh["message"] = (
                f"You take over my prototype {subject} from session {' and '.join(shut)}, which stays closed. First read "
                f"{prototype_asked.RECIPE}, whole, and code/prototypes/{subject}/. Then do this: "
                + told(fresh["n"], 0 if lone else len(into) + 1, g, nn, subject, view, pick, line, mine, fresh["ai"], shut[0]))
    else:
        # Only the holder knows the subject its line leaves unsaid.
        extra = f". The prototype is {subject}. Lock it in, and build nothing."
        lines = {n: f"{line} — {LOCK_IN}" + (extra if n != nn else "") for n in into}
        if fresh:
            fresh["message"] = (
                f"You take over my prototype {subject} from session {nn}, which stays closed. {line} — {LOCK_IN}. Lock it in "
                f"by Steps 2 to 4 of .claude/skills/prototype-lock-in/SKILL.md, and build nothing. Then write your report.md: "
                f"my pick, and what code/prototypes/{subject}/ shows of the reasons.")

    def typed():
        for n, pane in into.items():
            if not panes.say(pane, lines[n]):
                missed[n] = page.gone(n)
        said = ""
        if fresh:
            ai, why = fresh["ai"], prototype_ask.boots(fresh)
            if why:
                said = f"{ai} did not start: {why}"
            else:
                if alone:
                    prototype_ask.takes_over(subject, fresh["n"])
                task = "draws it" if messages else "locks it in"
                said = f"{closed_line(shut)}, so {ai} {task}, as session {fresh['n']}."
                for n in shut:
                    missed.pop(n)
        noted(subject, [m["words"].strip() for m in messages if set(m["to"]) - set(missed)])
        if missed:
            said = f"{said} {unreached(missed)}".strip()
            if set(into) <= set(missed) and (not fresh or set(shut) <= set(missed)):
                return said
        return serve.Said(json.dumps({"missed": sorted(missed), "said": said})) if missed or said else ""
    return serve.Typing(typed)

def noted(subject: str, words: list) -> None:
    """My words kept beside the newest round they were sent on: the next round's check reads that each is answered."""
    home = os.path.join(APP, subject)
    gens = generations(home) if words and subject else []
    if gens:
        path = os.path.join(home, prototypes.NOTES)
        sent_on = (registry.loaded(path) or {}).get("sent") or []
        registry.write_whole(path, json.dumps({"sent": [*sent_on, *({"on": gens[-1][0], "words": w} for w in words)]},
                                              indent=2, ensure_ascii=False) + "\n")

def told(n: str, i: int, g: int, nn: str, subject: str, view: str, pick: str, picked: str, mine: list,
         word: str = "", before: str = "") -> str:
    # G is 0 when the holder, NN, is alone: it claims its own, as its skill says. I is 0 when one session draws the
    # whole round. A session not started yet names its AI, WORD, and the closed one whose drawing it goes on from, BEFORE.
    co = ais.company({"ai": word} if word else registry.entries().get(n))
    routes = f"code/prototypes/src/routes/{subject}"
    named = lambda k: f"g{k}" if n == nn and co == "claude" else f"g{k} ({routes}/g{k}.tsx)"
    ended = lambda s: s if s[-1] in ".!?" else s + "."
    said = []
    for m in mine:
        start = m["from"] or ([pick or own(subject, view, before or n, nn)] if g else [])
        one = f"{picked or 'g' + (start or [view])[0]} — {sent.whole(nn, m['words'].strip())}"
        said.append(f"{ended(one)} Start from {' and '.join(map(named, start))}." if start else one)
    line = said[0] if len(said) == 1 else " ".join(f"({k}) {ended(one)}" for k, one in enumerate(said, 1))
    if not g:
        return line
    if not i:
        return (f"{ended(line)} Draw g{g} now, yourself, the next round of {subject}: my words are its brief, beside the last "
                f"one you drew from. {prototype_asked.way(subject)}. g{g} is claimed "
                f"already: claim nothing. Its files go in {routes}/g{g}/, its record in code/prototypes/{subject}/g{g}.json, "
                f"each variation with \"by\": \"{ais.COMPANIES[co]}\" and \"session\": \"{n}\", and \"notes\" listing each "
                f"thing I said here. Check it, then show me. My words only lock a look, asking no change → draw nothing, "
                f"and say so: I press Send on that look with no words, and "
                f"{'a fresh Claude session' if prototype_asked.asked(subject) else f'session {nn}'} builds it.")
    return (f"{ended(line)} Draw v{i} of g{g} alone, the next round of {subject}, in {routes}/g{g}/v{i}.tsx. "
            f"g{g} is claimed already: claim nothing. Then add v{i} to code/prototypes/{subject}/g{g}.json, beside "
            f"any other's, with \"by\": \"{ais.COMPANIES[co]}\" and \"session\": \"{n}\".")

def card_row(k: str, n: str, words: str, pick: str = "") -> str:
    """One row of a card, with a Pick when `pick` names its group, or "-" for the whole variation."""
    press = "" if not pick else (
        f'<button class="pk-pick" data-k="{k}"' + (f' data-g="{page.esc(pick)}" data-n="{n}"' if pick != "-" else "")
        + ' aria-pressed="false">Pick</button>')
    return f'<div class="pk-row" data-k="{k}" data-n="{n}"><span class="pk-w">{words}</span>{press}</div>'

def page_rows(k: str, held: list) -> str:
    """A row for each page of a round holding several, as flow_paths.pages lists them: a press opens it."""
    if len(held) < 2:
        return ""
    screens = [screen for _, screen in held]
    rows = "".join(f'<div class="pk-row" data-k="{k}" data-who="{page.esc(who)}" data-step="{page.esc(screen)}"><span class="pk-w">'
                   f'{page.esc(screen if screens.count(screen) == 1 else f"{screen} · {who}")}</span></div>' for who, screen in held)
    return f'<div class="pk-group"><span class="pp-lab">·</span><div class="pk-looks">{rows}</div></div>'

def variation_card(n, v: dict, held: list) -> str:
    k = f"{page.esc(n)}/{page.esc(v['id'])}"
    grouped, shown = looks(v)
    # Looks that compete are picked one by one, so the whole variation takes a Pick only without them.
    whole = "" if grouped else "-"
    if shown:
        grouped[""] = shown

    def row(item, group):
        number = page.esc(item["n"])
        return card_row(k, number, f'{number} · {page.esc(item.get("title", ""))}', group)
    rows = "".join(f'<div class="pk-group"><span class="pp-lab">{page.esc(g or "·")}</span>'
                   f'<div class="pk-looks">{"".join(row(item, g) for item in items)}</div></div>'
                   for g, items in grouped.items())
    came = f'<span class="dim">← {origin}</span>' if (origin := source(v)) else ""
    gone = "" if v.get("real", True) and v.get("route") else '<span class="pk-chip">file gone</span>'
    head = card_row(k, "", f'<b>{page.esc(v["id"])}</b>{came}{gone}', whole)
    return (f'<div class="pk-card" data-k="{k}">{head}'
            f'<p>{page.esc(v.get("direction", ""))}</p>{rows}{page_rows(k, held)}</div>')

# The library's pictures, and Chrome's own profile for drawing them.
SHOTS = os.path.join(registry.ROOT, ".claude", "state", "prototype-page")
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
# A picture is the route drawn at 1280 by 800, then shrunk to this width:
# a card's 473 on a screen of twice the density.
WIDTH = 946
# Marks a variation Chrome could not draw, so it is never tried again.
NONE = ".none"

def route_file(e: dict) -> str:
    return os.path.join(ROUTES, e["subject"], e["shown"] + ".tsx")

def picture(e: dict) -> str:
    # Named for the file as it stands and the width, so a change to either draws it again.
    when = modified(route_file(e))
    name = e["shown"].replace("/", "-", 1)
    return os.path.join(SHOTS, f"{e['subject']}--{name}--{when}-{WIDTH}.jpg") if e["route"] and when is not None else ""

def library() -> dict:
    """What I picked, each with its picture, and what I did not."""
    locked, saved = shelf()
    for e in locked:
        path = picture(e)
        e["picture"] = path if path and os.path.exists(path) else ""
        e["waits"] = bool(path) and not e["picture"] and not os.path.exists(path + NONE)
    return {"locked": locked, "saved": saved}

def shoot() -> None:
    # A card shows a still, never a live frame: a live frame is a whole app, and the library holds every
    # prototype I picked. One job runs at once; a second leaves. Nothing is drawn while the app is down, so no picture is
    # of an error.
    os.makedirs(SHOTS, exist_ok=True)
    with open(os.path.join(SHOTS, "shooting"), "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return
        while ports.answering(PORT):
            todo = [e for e in library()["locked"] if e["waits"]]
            if not todo:
                break
            for e in todo:
                draw_picture(f"http://localhost:{PORT}{at(e['route'])}", picture(e), 1280, 800, WIDTH)
        named = {os.path.basename(p) for e in shelf()[0] if (p := picture(e))}
        for name in registry.listing(SHOTS):
            if name.endswith((".jpg", NONE)) and name.removesuffix(NONE) not in named:
                os.remove(os.path.join(SHOTS, name))

# ---- the gallery's stills ------------------------------------------------------
#
# One small picture per option, at the size and in the situation in view.
# Its file is named for its subject, its variation, its stamp and its
# address, so an edit draws it anew, and a still drawn once is kept.

# A still's longest side: the gallery's, on a screen of twice the density.
STILL = 320
# A variation's address, as prototype.js asks for its still.
OF = re.compile(re.escape(BASE) + r"([a-z0-9-]+)/g(\d+)/(v\d+)\?[^#\s]*")
# What a still Chrome could not draw shows.
NO_STILL = (b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 72"><text x="64" y="40" font-size="10" '
            b'font-family="sans-serif" text-anchor="middle" fill="#888">No picture</text></svg>', "image/svg+xml")
# The stills asked for and not drawn yet: each one's path, then its
# address, its width and its height.
WANTED: dict = {}

def stills() -> str:
    return os.path.join(SHOTS, "stills")

def sources(subject: str) -> list:
    # A console's own screen, borrowed, is none of them.
    return (glob.glob(os.path.join(ROUTES, subject, "g*", "*"))
            + glob.glob(os.path.join(APP, subject, "frozen", "*"))
            + glob.glob(os.path.join(APP, "src", "shells", "*"))
            + glob.glob(os.path.join(ROUTES, "*", "-*")))

def modified(path: str):
    try:
        return int(os.path.getmtime(path))
    except OSError:
        return None

def shared_stamp(subject: str) -> int:
    # A sibling's edit must not invalidate this drawing.
    routes = os.path.join(ROUTES, subject) + os.sep
    return max((modified(f) or 0 for f in sources(subject) if not f.startswith(routes)), default=0)

def stamp(subject: str, k: str, shared=None) -> int:
    own = modified(os.path.join(ROUTES, subject, f"g{k}.tsx"))
    if own is None:
        return 0
    return max(own, shared_stamp(subject) if shared is None else shared)

def still(query: str) -> tuple:
    # The gallery shows stills, never live pages: live pages cost too much memory, and the big picture waited
    # behind them. One not drawn yet is wanted, and answers not found: drawn_page's DRAWN moves as it lands, and
    # the page asks again.
    q = urllib.parse.parse_qs(query)
    of, size = first(q, "of"), first(q, "size")
    m, s = OF.fullmatch(of), next((s for s in SIZES if s["key"] == size), None)
    when = stamp(m.group(1), f"{m.group(2)}/{m.group(3)}") if m and s else 0
    if not when:
        return b"No variation lives there.\n", "text/plain; charset=utf-8", 404
    named = hashlib.sha1(f"{of} {size}".encode()).hexdigest()[:12]
    path = os.path.join(stills(), f"{m.group(1)}--g{m.group(2)}-{m.group(3)}--{when}--{named}.jpg")
    if os.path.exists(path + NONE):
        return NO_STILL
    try:
        return Path(path).read_bytes(), "image/jpeg"
    except OSError:
        WANTED[path] = (f"http://localhost:{serve.PORT}{of}", s["w"], s["h"])
        GALLERY.want()
        return b"It is being drawn.\n", "text/plain; charset=utf-8", 404

def draw_stills(todo: list) -> None:
    """Draw each still TODO lists, as [path, address, width, height], then drop every still moved since, or gone."""
    os.makedirs(stills(), exist_ok=True)
    with open(os.path.join(SHOTS, "shooting"), "w") as lock:
        # It waits for the library's job to end: both share one Chrome profile.
        fcntl.flock(lock, fcntl.LOCK_EX)
        for path, address, w, h in todo:
            if not os.path.exists(path) and not os.path.exists(path + NONE):
                draw_picture(address, path, w, h, STILL)
        for name in registry.listing(stills()):
            m = re.fullmatch(r"([a-z0-9-]+)--g(\d+)-(v\d+)--(\d+)--.*", name)
            if m and int(m.group(4)) != stamp(m.group(1), f"{m.group(2)}/{m.group(3)}"):
                os.remove(os.path.join(stills(), name))

def draw_picture(address: str, path: str, w: int, h: int, longest: int) -> None:
    raw = path + ".png"
    # Two tries, since Chrome's first start can outlast the wait. An address it cannot draw leaves its mark.
    for _ in range(2):
        try:
            subprocess.run(["taskpolicy", "-b", CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                            "--no-first-run", "--no-default-browser-check",
                            f"--user-data-dir={os.path.join(SHOTS, 'chrome')}", f"--window-size={w},{h}",
                            "--virtual-time-budget=6000", f"--screenshot={raw}", address],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90, check=False)
        except subprocess.TimeoutExpired:
            pass
        if os.path.exists(raw):
            break
    shrunk = os.path.exists(raw) and subprocess.run(
        ["sips", "-Z", str(longest), "-s", "format", "jpeg", "-s", "formatOptions", "60", raw, "--out", path + ".part"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False).returncode == 0
    if shrunk:
        os.replace(path + ".part", path)
    else:
        Path(path + NONE).touch()
    for left in (raw, path + ".part"):
        Path(left).unlink(missing_ok=True)

def heard() -> list:
    held = [n for n in registry.listing(registry.WORK) if re.fullmatch(r"\d{2}", n)]
    homes = [os.path.join(APP, s) for s in registry.listing(APP) if generations(os.path.join(APP, s))]
    return ([APP, SHOTS, registry.WORK] + homes + [subject_file(n) for n in held]
            + [os.path.expanduser(f"{base}/sessions") for base in registry.LIVE])

SHELF_STYLE = "<style>\n" + page.shared("prototype-shelf.css") + "</style>\n"

def name_of(e: dict) -> str:
    return page.esc(e["subject"].replace("-", " ").capitalize())

def who(e: dict) -> str:
    """The name of the session that last held a prototype, without its number."""
    return page.esc(e["title"].removeprefix(f"{e['number']}-")) if e["number"] else "Session unknown"

def dated(e: dict) -> str:
    return time.strftime("%-d %B, %H:%M", time.localtime(e["at"])) if e["at"] else ""

def card(e: dict) -> str:
    """One prototype I picked: its picture, its name, then its session and date."""
    # The picture rides inside the page, so the page asks for nothing more.
    if e.get("picture"):
        data = base64.b64encode(Path(e["picture"]).read_bytes()).decode()
        shown = f'<img alt="" src="data:image/jpeg;base64,{data}">'
    else:
        shown = f'<div class="stub">{"Drawing its picture…" if e.get("waits") else "No picture"}</div>'
    line = " · ".join(filter(None, (e["number"], who(e), dated(e))))
    return (f'<a class="card" href="{page.esc(alone_at(e["subject"]))}"><div class="thumb">{shown}</div>'
            f'<div class="cap"><b>{name_of(e)}</b><span>{line}</span></div></a>')

HEADS = ("Prototype", "Session", "Generations", "Variations", "Newest round")

def line(e: dict) -> str:
    """One prototype not picked: its row, its name opening every generation and variation."""
    number = f'<b>{e["number"]}</b>' if e["number"] else ""
    holds = (f'<a href="{page.esc(alone_at(e["subject"], e.get("draws", "")))}">{name_of(e)}</a>',
             f'<span class="who">{number}{who(e)}</span>', e["generations"], e["variations"], dated(e))
    return "<tr>" + "".join(f'<td data-head="{head}"{" class=count" if isinstance(held, int) else ""}>{held}</td>'
                            for head, held in zip(HEADS, holds, strict=True)) + "</tr>"

def look_card(console: str, mine: dict) -> str:
    swatches = "".join(f'<i style="background:{page.esc(v)}" title="{page.esc(n)}"></i>'
                       for n, v in mine.get("colours", []) if v.startswith("#"))
    letters = "".join(f'<span style="font-size:{page.esc(v.split(" / ")[0])}">Aa</span>'
                      for _, v in mine.get("sizes", [])[2:7])
    line = (f'{len(mine.get("colours", []))} colours · {len(mine.get("sizes", []))} text sizes · '
            f'one {mine.get("unit", 4)}px unit · its parts')
    return (f'<a class="card" href="{BASE}my-look/{console}" target="_blank">'
            f'<div class="thumb look-thumb"><div class="look-swatches">{swatches}</div>'
            f'<div class="look-aa">{letters}</div></div>'
            f'<div class="cap"><b>{console.replace("-", " ").capitalize()}</b><span>{line}</span></div></a>')

def draw_shelf(d: dict) -> str:
    """The page's three sections: what I picked, what I did not, my look, closed at every visit."""
    mine, picked = values(), d["locked"]
    rest = sorted(d["drawing"] + d["saved"], key=lambda e: -e["at"])
    table = (f'<table><thead><tr>{"".join(f"<th>{head}</th>" for head in HEADS)}</tr></thead>'
             f'<tbody>{"".join(map(line, rest))}</tbody></table>')
    body = (STYLE + SHELF_STYLE + '<div id="items"><section class="item on shelf">'
            f'<h2 class="sec">Picked · {len(picked)}</h2>'
            + (f'<div class="thumbs previews">{"".join(map(card, picked))}</div>' if picked
               else '<p class="none">No prototype is picked.</p>')
            + f'<h2 class="sec">Not picked · {len(rest)}</h2>'
            + (table if rest else '<p class="none">Every prototype is picked.</p>')
            + '<details><summary><h2 class="sec">My look</h2></summary>'
            f'<div class="thumbs">{"".join(look_card(c, mine) for c in MY_LOOK)}</div></details>'
            '</section></div>\n' + page.TABS)
    return page.render("00-prototypes", [("", body)], page.head("prototype", "band 00", "Prototypes"), refresh=0)

def missing(d: dict) -> bool:
    return os.path.exists(CHROME) and any(e["waits"] for e in d["locked"])

def shot(*args) -> subprocess.Popen:
    return subprocess.Popen([sys.executable, os.path.abspath(__file__), *(args or ("shoot",))],
                            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            start_new_session=True)

# Drawing runs off the request path. The library and gallery share one Chrome profile.
NO_SUCH = "This page takes no such press. Nothing was typed."
# The jobs this process started last: the library's, then the gallery's.
JOB: list = [None, None]

def shooting() -> None:
    if PICTURES.wanted() and available(0) and missing(library()) and ports.answering(PORT):
        JOB[0] = shot()

def available(index):
    return not JOB[index] or JOB[index].poll() is not None

def asking() -> None:
    for path in list(WANTED):
        if os.path.exists(path) or os.path.exists(path + NONE):
            WANTED.pop(path, None)
    if WANTED and os.path.exists(CHROME) and available(1) and ports.answering(PORT):
        todo = [[path, *how] for path, how in reversed(list(WANTED.items()))]
        JOB[1] = shot("stills", json.dumps(todo))
        for path, *_ in todo:
            WANTED.pop(path, None)

PICTURES = reader.Reader(shooting)
GALLERY = reader.Reader(asking)
# What 1100 reads off the draws for this page: lib/reader.py.
READERS = [PICTURES, GALLERY]

def asked(query: str) -> tuple:
    return destination(urllib.parse.parse_qs(query))

def destination(q: dict) -> tuple:
    subject, session = first(q, "subject"), first(q, "session")
    subject = subject if SUBJECT.fullmatch(subject) and subject not in TAKEN else ""
    if re.fullmatch(r"\d{2}", session):
        return subject, session
    # Named alone, a prototype drawn from my own words opens on who draws it.
    n = prototype_asked.asked(subject).get("session", "")
    return subject, n if n and prototypes.on_hub(n) == subject else "00"

def studio_of(query: str) -> str:
    """The variation an address opens in the studio, as 7/v1, or none."""
    k = first(urllib.parse.parse_qs(query), "studio")
    return k if PICK.fullmatch(k) else ""

def readable(nn: str, subject: str) -> dict:
    # A file cut short, or not a generation, stands as its number alone, unreadable. `sessions` is each session a
    # message may be for: those on this prototype, `here`, then every other one running. `holder` is NN, or, with
    # no session, the one that last held it. `waits` is the newest round's number while its check has not proved it:
    # I never see that round, nor who draws it.
    gens = []
    for n, p in generations(os.path.join(APP, subject)):
        g = load(p)
        items = g.get("variations")
        if isinstance(items, list) and all(isinstance(v, dict) and v.get("id") for v in items):
            g.setdefault("generation", n)
            gens.append(g)
        else:
            gens.append({"generation": n, "variations": [], "unreadable": True})
    waits = gens.pop()["generation"] if gens and prototype_shown.unfit(subject) else 0
    held, shows = registry.entries(), nn == "00"
    named = [nn] + [str(v.get("session")) for g in gens for v in g["variations"]]
    # Drawn from my own words, my words go to its one drawer, whoever drew an earlier round.
    words = "" if shows else prototype_asked.asked(subject).get("words", "")
    here = [] if shows else [nn] if words and nn in held else sorted({n for n in named if n in held})
    sessions = {} if shows else {
        n: {"co": (co := ais.company(held.get(n))), "company": ais.COMPANIES.get(co, ""), "colour": colour, "word": word, "name": name}
        for n, (colour, word, name) in sorted(page.colours().items()) if n in here or colour != "grey"}
    return {"nn": nn, "tag": "band 00" if shows else plans.label(nn), "subject": subject, "generations": gens,
            "waits": waits, "holder": stamped(subject)[0] if shows else nn, "held": held, "here": here, "sessions": sessions,
            "words": words}

# Each company's icon in its circle, made once, so every draw reads the
# same: the page's script gives each copy gradient ids of its own.
CIRCLES = {co: ais.circle(co) for co in ais.COMPANIES}

def drawn_page(d: dict, studio: str = "") -> str:
    # Every handler is its scripts': picking prototype.js's, tweaking studio.js's. Opened with no session, it only
    # shows: no Send, no messages, nothing picks. A button leads back to the library, hidden inside a session's tab.
    nn, subject = d["nn"], page.esc(d["subject"])
    gens = [g for g in d["generations"] if g["variations"]]
    shows = nn == "00"
    watch = live.watch((registry.entries().get(nn) or {}).get("session_id", "") if not shows else "")
    off = "" if gens else " disabled"
    back = '<button class="all" id="back" title="All prototypes">← <span>All prototypes</span></button>'
    to = f"Send to {nn}" if d["words"] else "Send"
    sit = (f'<div class="pp-sit" id="sit">{choice("look", "Light", "Dark")}{choice("language", "English", "Spanish")}</div>'
           '<button class="pp-tog on" id="open" title="Shows the page alone at 100%, in a tab of its own">Full size</button>'
           # Last, since it shows only while options compare: nothing moves as it comes and goes.
           '<button id="diff" hidden title="Outline what differs between the frames compared">Differences</button>'
           ) if gens else ""
    # The left tools lead the middle, never the family's corner: inside
    # 1100's hub, the head drops that corner.
    tools = (f'<span class="st-tools">{toggle("pane-tog", "l", "Panel", bare=True)}'
             # Its rows sit in #gallery-as: #gallery is the gallery itself.
             + choice("gallery", *GALLERY_SHOWS, now=1, rows_at="gallery-as")
             # One switch: Point, Box and Arrow, one on at most.
             + f'<span class="pp-draw-tools"><button id="point" title="Click a part to point at it">{POINT}Point</button>'
             + '<button id="box" title="Drag on the frame to box an area">▭ Box</button>'
             + '<button id="arrow" title="Drag on the frame to draw an arrow">→ Arrow</button></span>'
             + frame_menus() + sit + '</span>')
    # A first round still being drawn says who draws it: no card does yet.
    who = f'<span class="chip g" style="--c:var(--grey)">{CIRCLES[ais.company(d["held"].get(nn))]}{nn}</span>' if d["words"] and not gens else ""
    top = page.head("prototype", d.get("tag", ""),
                    f'{back}<span class="pp-title">{who}<b>{subject}</b><span class="now" id="now"></span></span>'
                    + (tools if gens else ""),
                    f'<button id="send"{" hidden" if shows else off}>{to}</button>')
    scripts = page.TABS + "".join(f'<script src="{live.src(name)}"></script>\n'
        for name in ("proto-read.js", "held-pictures.js", "prototype.js", "studio.js"))
    if not gens:
        lost = "".join(f'<p class="note">G{page.esc(g["generation"])} is unreadable.</p>' for g in d["generations"])
        first_round = d["waits"] or (1 if d["words"] and not d["generations"] else 0)
        none = f"G{first_round} is being drawn" if first_round else "No generation yet"
        mine = f'<p class="asked">{page.esc(d["words"])}</p>' if d["words"] else ""
        empty = f'<div class="empty"><p>{page.esc(none)}</p>{mine}</div>' if mine else page.blank(none)
        return page.render(f"{nn}-prototype", [("", watch + STYLE + empty + lost
                                                 + "\n" + scripts)], top, refresh=0)
    # Review's variations: every generation, newest first, a card per variation.
    pane = [f'<div class="pk-gen"><div class="pk-gh"><b>G{d["waits"]}</b><span class="dim">Being drawn. It shows once '
            'it proves your look.</span></div></div>'] if d["waits"] else []
    found = {}
    for g in reversed(d["generations"]):
        n = page.esc(g["generation"])
        warning = '<span class="dim">This generation\'s file is unreadable.</span>' if g.get("unreadable") else ""
        held = pages(g)
        cards = "".join(variation_card(g["generation"], v, held) for v in g["variations"])
        pane.append(f'<div class="pk-gen"><div class="pk-gh"><b>G{n}</b>{warning}</div>{cards}</div>')
        for v in g["variations"]:
            found[f"{g['generation']}/{v['id']}"] = {
                "route": at(v["route"]) if v.get("real", True) and v.get("route") else "",
                "from": v.get("from") or "", "drew": drew(v, d["holder"], d["held"]),
                "direction": v.get("direction", ""), "looks": v.get("looks") or []}
    newest = gens[-1]
    # Each generation's drawings open, and move, along its own record's steps.
    walks = {str(g["generation"]): walk(g) for g in gens}
    main = ('<main class="pp-main" id="main">'
            '<div class="pp-stage" id="stage"></div><div class="pp-gallery" id="gallery"></div>'
            + ("" if shows else '<button class="pk-bar" id="pickbar"></button>')
            + f'<div class="bar{" hide" if shows else ""}" id="pbar"><div class="lab">'
            '<span class="st" id="st"></span></div><div class="pp-parts" id="parts"></div>'
            f'<textarea id="fb" placeholder="Feedback" aria-label="Feedback"></textarea>{sent.row()}</div></main>')
    drawn_now = sorted(n for n in registry.listing(stills()) if n.startswith(f"{d['subject']}--"))
    shared = shared_stamp(d["subject"])
    data = json.dumps({"VARIATIONS": found, "BASE": BASE, "SUBJECT": d["subject"], "SESSION": nn,
                       "STAMPS": {k: stamp(d["subject"], k, shared) for k in found},
                       "DRAWN": hashlib.sha1("\n".join(drawn_now).encode()).hexdigest()[:8],
                       "FIRST": f"{newest['generation']}/{newest['variations'][0]['id']}",
                       "START": studio if studio in found else "",
                       "WALKS": walks,
                       "VALUES": values(), "SIZES": SIZES, "SESSIONS": d["sessions"], "HERE": d["here"],
                       # One drawer alone hears my words: no other session is offered.
                       "ALONE": bool(d["words"]),
                       "CIRCLES": CIRCLES}).replace("</", "<\\/")
    tabs = panel("".join(pane), shows)
    body = (watch + STYLE + STUDIO_STYLE + f'<aside class="pk-pane{" alone" if d["words"] else ""}" id="pane">{tabs}</aside>\n' + main
            + f'<script type="application/json" id="proto">{data}</script>\n' + scripts)
    return page.render(f"{nn}-prototype", [("", body)], top, refresh=0)

def panel(cards: str, shows: bool) -> str:
    def region(key, label, content=""):
        return (f'<div class="pk-part" id="pk-{key}" role="region" aria-label="{label}" tabindex="0">'
                f'{content}</div>')
    # The divider's place is prototype.js's: it moves it, and says it here.
    def grip(label, controls, identifier=""):
        return (f'<div class="pk-grip"{identifier} role="separator" tabindex="0" aria-label="{label}" '
                f'aria-orientation="horizontal" aria-controls="{controls}" '
                'title="Drag to resize, or use the up and down arrows"></div>')
    review = region("variations", "Generations and variations", cards)
    if not shows:
        review += grip("Variations", "pk-variations pk-feedback", ' id="pk-grip"') + region("feedback", "Feedback")
    edit = region("edit", "Edit", '<div id="panel"></div>') + grip("Edit", "pk-edit pk-parts")
    edit += region("parts", "Parts", '<h2 class="pp-h">Parts</h2><div id="parts-list"></div>')
    tabs = "".join(f'<button data-tab="{name.lower()}">{name}</button>' for name in ("Review", "Edit"))
    return (f'<div class="pk-tabs" id="tabs">{tabs}</div><div class="pk-tab" id="tab-review">{review}</div>'
            f'<div class="pk-tab" id="tab-edit" hidden>{edit}</div>')

def drawn_shelf() -> str:
    PICTURES.want()
    body = draw_shelf({**library(), "drawing": drawing()})
    return body.replace(page.TABS, live.watch() + page.TABS, 1)

def drawn(query: str) -> str:
    subject, nn = asked(query)
    return drawn_page(readable(nn, subject), studio_of(query)) if subject else drawn_shelf()

def files(query: str) -> list:
    subject, nn = asked(query)
    if subject:
        home = os.path.join(APP, subject)
        out = ([APP, home, TOKENS, *stylesheet.files(CONSOLE), SHOTS, stills()] + [os.path.join(home, f) for f in registry.listing(home)]
               + sources(subject) + registry.watched([nn]))
        # Each session's record and plan name the tag.
        for n in registry.entries():
            folder = registry.folder(n)
            out.extend(os.path.join(folder, f) for f in (registry.RECORD, plans.PLAN))
        return list(dict.fromkeys(out))
    out = heard()
    for home in out[3:]:
        if home.startswith(APP + os.sep):
            out += [os.path.join(home, f) for f in registry.listing(home)]
    out.extend(route_file(e) for e in shelf()[0])
    out.extend(os.path.join(registry.folder(n), registry.RECORD) for n in registry.entries())
    return list(dict.fromkeys([*out, TOKENS, *stylesheet.files(CONSOLE)]))

def taken(form: dict):
    act = first(form, "act", "send")
    # A press reaches the page without a query.
    subject, nn = destination(form)
    if act == "picture":
        return sent.picture(nn, form)
    if act != "send":
        return NO_SUCH
    return take(nn, subject, form)

# One option on my tab, as prototype.js's ticked() names it: its drawing, then its look, if any.
OPTION = re.compile(r"(\d+)/(v\d+)\|([\w.]*)")
GRIP = ('<svg width="14" height="18" viewBox="0 0 14 18" fill="currentColor">'
        + "".join(f'<circle cx="{x}" cy="{y}" r="1.5"/>' for y in (3, 9, 15) for x in (4, 10)) + "</svg>")
BACK = ('<svg aria-hidden="true" width="14" height="14" viewBox="0 0 16 16" fill="none" stroke="currentColor" '
        'stroke-width="2"><path d="M7 3 2 8l5 5M2 8h12"/></svg>')

def opened(q: dict, subject: str) -> list:
    """Each option a Full size address names, as (its name, its drawing's address)."""
    stands = {k: first(q, k) for k in ("who", "step", "data")}
    shown = []
    for g, v, n in (m.groups() for s in q.get("show", []) if subject and (m := OPTION.fullmatch(s))):
        drawings = load(os.path.join(APP, subject, f"g{g}.json")).get("variations") or []
        one = next((d for d in drawings if d.get("id") == v and d.get("route")), None)
        if one:
            look = next((x for x in one.get("looks") or [] if str(x.get("n")) == n), {})
            asks = {k: x for k, x in (*stands.items(), ("show", n), ("look", first(q, "look", "light"))) if x}
            shown.append((v, str(look.get("title") or one.get("direction") or v),
                          f"{at(one['route'])}?{urllib.parse.urlencode(asks)}"))
    # Two drawings' looks may share a name, as Proposed.
    names = [name for _, name, _ in shown]
    return [(f"{v} · {name}" if names.count(name) > 1 else name, to) for v, name, to in shown]

def full_size(query: str) -> str:
    """The options on my tab, each alone at the window's own size, one in view: full-size.js switches them."""
    # Built bare, never by page.render: shell.js zooms a page, and this one shows at 100%.
    q = urllib.parse.parse_qs(query)
    subject, nn = destination(q)
    shown = opened(q, subject)
    frames = "".join(f'<iframe title="{page.esc(name)}" '
                     + (f'class="on" src="{page.esc(to)}"' if not i else f'data-src="{page.esc(to)}"') + "></iframe>"
                     for i, (name, to) in enumerate(shown))
    picks = "".join(f'<button class="btn" data-at="{i}" aria-pressed="{str(not i).lower()}" '
                    f'aria-keyshortcuts="{i + 1}">{page.esc(name)}</button>' for i, (name, _) in enumerate(shown))
    back = page.esc(f"{BASE}?{urllib.parse.urlencode({'subject': subject, 'session': nn})}")
    return ('<!doctype html>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f'<title>{page.esc(shown[0][0] if shown else subject)}</title>\n'
            f'<style>\n{page.shared("shell.css")}{page.shared("full-size.css")}</style>\n'
            + (frames or page.blank("This drawing is gone"))
            + f'<div id="pill" role="group" aria-label="Full size" data-back="{back}">'
            f'<span class="handle" title="Drag to move" aria-hidden="true">{GRIP}</span><span class="group">{picks}</span>'
            f'<button class="btn" id="back" aria-keyshortcuts="Escape">{BACK}Back to the tab</button></div>\n'
            f'<script src="{live.src("full-size.js")}"></script>\n')

# The page's contract, lib/live.py's: its address, BASE alone, its query
# naming the subject and the session; its draw, its files, its take. Then
# its options at full size, and the gallery's stills, each at its own query.
LIVE = [live.Page(re.escape(BASE), drawn, files=files, take=taken, query=True),
        live.Page(re.escape(BASE) + "full", full_size, files=lambda query: [os.path.join(APP, asked(query)[0])], query=True),
        live.Page(re.escape(BASE) + "still", still, files=lambda query: [SHOTS, stills()], query=True)]

def main() -> None:
    ap = argparse.ArgumentParser(
        description="1100 draws the prototype page itself, through drawn, files, taken and LIVE, lib/live.py's "
                    "contract; 1400 serves the variations alone. These two verbs are the picture jobs it starts.")
    ap.add_argument("verb", choices=["shoot", "stills"],
                    help="shoot: draws the library's pictures missing; stills: draws the gallery's stills TODO lists")
    ap.add_argument("todo", nargs="?", default="[]", help="for stills: a JSON list of [path, address, width, height]")
    args = ap.parse_args()
    if args.verb == "shoot":
        shoot()
    else:
        draw_stills(json.loads(args.todo))

if __name__ == "__main__":
    main()
