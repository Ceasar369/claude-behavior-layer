#!/usr/bin/env python3
"""walk-shots-page.py — a session's Screenshots tab: each step it pictured, Mac beside phone, and my notes on them."""

import functools
import glob
import hashlib
import json
import os
import re
import struct
import sys
import time

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import drive  # noqa: E402
import live  # noqa: E402
import page  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402
import shot_labels  # noqa: E402
import shot_path  # noqa: E402

WALK = "walk"
SHOT = re.compile(r"(\d+)([A-Z]*)(?:-[\w-]+)?\.png")
# A numbered name, read: its step, its size said first, its title, its language, its width.
NAMED = re.compile(r"(\d+[A-Z]*)(?:-((?i:mac|phone))(?=-|$))?(?:-(.+?))??(?:-(en|es))?(?:-(\d{3,4}))?")
# A picture narrower than this is a phone's: no Mac window of ours is.
PHONE = 600
# The size words of shot_path that are a phone's, held sideways or not.
PHONES = tuple(w for w in shot_path.SIZES if w.startswith("phone"))
SPEEDS = [1, 1.5, 2, 3]
BASE = 1500
# A driver's plan of teams, tools/teams.py's, and a looks picture's name.
TEAMS = "teams.json"
PICTURE = re.compile(r"([a-z0-9]+(?:-[a-z0-9]+)*)-(\d+)\.png")
NO_PICTURE = "No picture of this drive yet"
# The rail's heading over a session's own walk/ pictures, beside its teams' or missions'.
OWN = "This session"
# The heading of each picture whose name SHOT refuses.
UNNAMED = "Not labelled"
# The kinds whose site holds walks, or generations: any other's holds its pages directly.
WALKED = ("Ours", "Prototype")


# ---- what the walk left -----------------------------------------------------------

def read(path: str) -> dict:
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def sources(nn: str) -> list:
    """Each walk folder session NN's tab draws, under its heading: its own, then its plan's missions', or its one mission's."""
    lead, k = plans.owners(registry.entries()).get(nn, (nn, "*"))
    out = [(os.path.join(registry.folder(nn), WALK), OWN)]
    for base in missions(lead, k):
        k = os.path.basename(base)[:-len("-walk")]
        out.append((base, " · ".join(filter(None, (f"{lead}-{k}", plans.mission(lead, k).get("name"))))))
    return out


def missions(lead: str, k: str = "*") -> list:
    """The walk folder of mission K in LEAD's plan, or of each."""
    at = os.path.join(registry.folder(lead), "missions")
    return sorted(os.path.join(at, n) for n in registry.listing(at)
                  if n.endswith("-walk") and not n.startswith(".") and k in ("*", n[:-len("-walk")]))


def folders(base: str) -> list:
    """A walk folder and every folder inside it."""
    inner = registry.kept(base, below)
    return [] if inner is None else [base, *(deep for name in inner for deep in folders(os.path.join(base, name)))]


def below(here: str):
    """The folders right inside HERE, read again by registry.kept() only once a name in it moved."""
    try:
        with os.scandir(here) as found:
            return [e.name for e in found if e.is_dir(follow_symlinks=False)]
    except OSError:
        return None


def title(journey: str) -> str:
    """A journey's title: its folder's name, in plain words."""
    return journey.replace("-", " ").capitalize()


def teams(nn: str) -> list:
    """Each team driver NN drives, as [(seat, its line)]; any session but a driver drives none."""
    if not drive.record(nn).get("thinker"):
        return []
    got = read(os.path.join(registry.folder(nn), TEAMS)).get("teams")
    return [(t["seat"], f"{t['seat']} · {t['name']}" if t.get("name") else t["seat"])
            for t in (got if isinstance(got, list) else []) if isinstance(t, dict) and t.get("seat")]


def looks(nn: str, seat: str) -> list:
    """Every looks folder of lead SEAT: in its own while it runs, in driver NN's once it has stopped."""
    base = os.path.join(registry.folder(seat), drive.REPORTS)
    handed = os.path.join(registry.folder(nn), drive.LOOKS, seat)
    return ([os.path.join(base, k, drive.LOOKS) for k in sorted(registry.listing(base))]
            + [os.path.join(handed, k) for k in sorted(registry.listing(handed))])


def pictures(nn: str) -> list:
    """Every looks picture driver NN's tab draws, by team, flow, look, ending, then width, wider first."""
    out = []
    for seat, line in teams(nn):
        newest = {}
        for file in (f for base in looks(nn, seat) for f in glob.glob(os.path.join(base, "*", "*", "*.png"))):
            flow, look, name = file.split(os.sep)[-3:]
            if m := PICTURE.fullmatch(name):
                got = shot(file, j=f"{seat}/{flow}", team=line, journey=flow, name=f"{look} · {m[1]} · {m[2]}",
                           step=("", f"{look} · {m[1]}", "", "Phone" if int(m[2]) < PHONE else "Mac", ""), label={})
                key = (flow, look, m[1], -int(m[2]))
                if got and got["at"] >= newest.get(key, got)["at"]:
                    newest[key] = got
        out += [newest[k] for k in sorted(newest)]
    return out


def shot(file: str, **said) -> dict:
    """One picture as the tab draws it, with what is SAID of it, or nothing once its file is gone."""
    try:
        st = os.stat(file)
    except OSError:
        return {}
    at = st.st_mtime
    return {**said, "time": time.strftime("%H:%M", time.localtime(at)), "at": at, "file": file,
            "size": measured(file, st.st_mtime_ns),
            # Its own address: a picture taken again is another one, so no browser shows the older.
            "id": str(int(hashlib.sha1(f"{file}|{st.st_mtime_ns}".encode()).hexdigest()[:12], 16))}


@functools.lru_cache(maxsize=8192)
def measured(file: str, _written: int) -> tuple:
    """A PNG's width and height, from its first bytes; (0, 0) for a file that is none."""
    try:
        with open(file, "rb") as f:
            head = f.read(24)
        return struct.unpack(">II", head[16:24]) if head[:8] == b"\x89PNG\r\n\x1a\n" else (0, 0)
    except (OSError, struct.error):
        return 0, 0


def read_name(name: str, width: int) -> tuple:
    """A numbered picture's step, as (number, title, language, "Mac" or "Phone", look: "dark", "before"...); WIDTH is its own."""
    if m := shot_path.NAME.fullmatch(name + ".png"):
        look = "-".join(filter(None, ("dark" if m["dark"] else "", m["state"] or "")))
        return m[1], title(m["step"]), m["lang"], "Phone" if m["size"] in PHONES else "Mac", look
    n, size, words, lang, wide = NAMED.fullmatch(name).groups()
    phone = size.lower() == "phone" if size else int(wide or width) < PHONE
    return n, title(words or ""), lang or "", "Phone" if phone else "Mac", ""


def shots(nn: str) -> list:
    """Every screenshot session NN's tab draws: its walks', after its drive's pictures when a driver."""
    return (pictures(nn) if teams(nn) else []) + walked(nn)


def walked(nn: str) -> list:
    """Every screenshot session NN's walks keep, walk by walk, each journey in step order, the unnamed last."""
    # Each screenshot is {j, team, journey, name, step, label, time, at, file, size, id}: j its group, file an
    # absolute path, step read_name()'s, size in pixels.
    out = []
    for base, team in sources(nn):
        groups = {}
        for here in folders(base):
            inside = os.path.relpath(here, base)
            # Its section leads: a peer's research files each peer as one section, so the peer's name shows.
            where = " · ".join(title(p) for p in inside.split(os.sep)[-2:] if p != ".")
            labels = shot_labels.read(here)
            for name in (n for n in registry.listing(here) if n.endswith(".png") and not n.startswith(".")):
                file = os.path.join(here, name)
                m = SHOT.fullmatch(name)
                journey = where or "Pictures" if m else " · ".join(filter(None, (UNNAMED, where)))
                if got := shot(file, j=f"{base}/{inside}/{not m}", team=team, journey=journey, name=name[:-4],
                               label=shot_labels.of(labels, name, file)):
                    wide = got["size"][0]
                    got["step"] = read_name(name[:-4], wide) if m else ("", name[:-4], "", "Phone" if wide < PHONE else "Mac", "")
                    order = (int(m[1]), m[2], name) if m else (got["at"], "", name)
                    groups.setdefault((not m, inside), []).append((order, got))
        for k in sorted(groups, key=lambda k: (k[0], min(s["at"] for _, s in groups[k]))):
            out += [s for _, s in sorted(groups[k], key=lambda g: g[0])]
    return out


def world(nn: str) -> dict:
    """Everything the tab draws for session NN: its tag and its screenshots."""
    return {"nn": nn, "tag": plans.label(nn, plans.owners(registry.entries())), "shots": shots(nn)}


# ---- the page -----------------------------------------------------------------------

# The Prototype tab's own frame, then what a still picture adds to it.
CSS = "<style>\n" + page.shared("prototype.css") + page.shared("walk-shots.css") + "</style>"
# Each tab's pictures as last drawn, by id, so a picture's fetch never reads every folder again.
DRAWN: dict = {}


def answer(nn: str, rest: str):
    """One screenshot of the tab, /pic/ID, as its bytes and their type, or None once it is gone."""
    if not (m := re.fullmatch(r"/pic/(\d+)", rest)):
        return None
    file = DRAWN.get(nn, {}).get(m[1]) or next((s["file"] for s in shots(nn) if s["id"] == m[1]), "")
    try:
        with open(file, "rb") as f:
            return f.read(), "image/png"
    except OSError:
        return None


def sheet(nn: str, s: list) -> list:
    """Session NN's screenshots, S, as the tab shows them: each journey, its steps, then each step's pictures."""
    # A step is {n, title, label, look, pics, alt}; pics is {language: {"Mac" or "Phone": a picture}} of its look,
    # "" or "dark", "before", "dark-after"; alt holds its other looks the same way. Two pictures of one step,
    # look, language and size are two steps: none hides behind another.
    out, was, places = [], None, {}
    for x in s:
        if x["j"] != was:
            was, places = x["j"], {}
            out.append({"team": x["team"], "who": f"{nn} · {OWN}" if x["team"] == OWN else x["team"],
                        "journey": x["journey"], "steps": []})
        n, name, lang, size, look = x["step"]
        j = out[-1]
        held = lambda p: p["pics"] if p["look"] == look else p["alt"].get(look, {})
        step = next((p for p in places.get((n, name), []) if size not in held(p).get(lang, {})), None)
        if not step:
            step = {"n": n, "title": name, "label": x["label"], "look": look, "pics": {}, "alt": {}}
            j["steps"].append(step)
            places.setdefault((n, name), []).append(step)
        step["label"] = step["label"] or x["label"]
        (step["pics"] if step["look"] == look else step["alt"].setdefault(look, {})).setdefault(lang, {})[size] = {
            "id": x["id"], "file": os.path.relpath(x["file"], registry.ROOT), "w": x["size"][0], "h": x["size"][1], "time": x["time"]}
    return grouped(out)


def grouped(journeys: list) -> list:
    """JOURNEYS under one heading per company, its pages as one journey, and one per site, each walk inside it."""
    # Each gains its group, the heading, and inside, its walk's name, "" for a company's pages.
    out = {}
    for j in journeys:
        of = next((s["label"] for s in j["steps"] if s["label"].get("site")), {})
        group, inside = j["journey"], ""
        # A misnamed picture keeps a heading of its own, so its fault shows.
        if of and not group.startswith(UNNAMED):
            group = title(of["site"]) if shot_path.SLUG.fullmatch(of["site"]) else of["site"]
            if of.get("kind") in WALKED:
                inside = j["journey"].removeprefix(f"{group} · ")
            elif len(j["steps"]) == 1:
                # A page alone in its folder counts nothing.
                j["steps"][0]["n"] = ""
        walks = out.setdefault((j["team"], group), {})
        if inside in walks:
            walks[inside]["steps"] += j["steps"]
        else:
            walks[inside] = {**j, "group": group, "inside": inside, "journey": " · ".join(filter(None, (group, inside)))}
    return [j for walks in out.values() for j in walks.values()]


# ---- my notes, sent -----------------------------------------------------------------

# What a pane may be doing as my notes are typed: a working session queues them.
OK = ("idle", "shell", "busy")
# The most characters one note is typed with.
LONGEST = 4000


def ours(file: str) -> bool:
    """Whether a note's FILE, from the project's root, is a picture in a session's folder."""
    path = os.path.normpath(os.path.join(registry.ROOT, file))
    return path.startswith(registry.WORK + os.sep) and path.endswith(".png") and "\n" not in path


def take(nn: str, form: dict):
    """Send, pressed: my notes typed into session NN's pane, each after its picture's path, or why not."""
    try:
        notes = [(n["file"], panes.flat(n["text"])) for n in json.loads((form.get("notes") or ["[]"])[0])]
    except (ValueError, KeyError, TypeError, AttributeError):
        return "Those notes could not be read. Nothing was typed."
    if not notes or not all(ours(f) and 0 < len(t) <= LONGEST for f, t in notes):
        return "A note names no picture, or holds no words. Nothing was typed."
    why, _, pane = page.typable(nn, OK)
    if why:
        return why
    line = "My notes on your screenshots: " + " ".join(f"{i}. {f}: {t}" for i, (f, t) in enumerate(notes, 1))
    return serve.Typing(lambda: "" if panes.say(pane, line) else page.gone(nn))


def tab(nn: str):
    """Session NN's tab, as (its line, the file it began with), or None with no screenshot."""
    s = shots(nn)
    if teams(nn):
        return (f"{len(s)} picture{'s' if len(s) != 1 else ''}" if s else NO_PICTURE,
                os.path.join(registry.folder(nn), TEAMS))
    if not s:
        return None
    s.sort(key=lambda x: x["at"])
    return f"{s[-1]['journey']} · {len(s)}", s[0]["file"]


def heard() -> list:
    """What 1100 hears for every session's tab: each walk folder and each driver's kept looks."""
    out = []
    for nn in registry.listing(registry.WORK):
        if not re.fullmatch(r"\d{2}", nn):
            continue
        out += kept(nn)
        out.append(os.path.join(registry.folder(nn), "missions"))
        for base in [os.path.join(registry.folder(nn), WALK), *missions(nn)]:
            out += folders(base)
    return out


# ---- the page on the contract --------------------------------------------------
#
# 1100 draws the frame, empty. The screenshots go as data beside it, and the
# page's own script, .claude/pages/scripts/walk-shots.js, fills each part from
# them, so a new screenshot moves nothing I look at. Each screenshot's bytes
# ride on answer()'s /pic/ID.

def menu(mid: str, name: str, rows: str) -> str:
    """One dropdown of the rail: its name, the value picked, and its list."""
    return (f'<details class="pp-size" id="{mid}"><summary><span class="menu-name">{name}</span>'
            f'<span id="{mid}-now"></span></summary><div class="pp-size-list">{rows}</div></details>')


def rail() -> str:
    """The top rail: the step in view, each button, then Send."""
    proto = page.tool("prototype-page")
    choose = lambda names: "".join(f'<button data-v="{v}"><span class="tick"></span>{w}</button>' for v, w in names)
    zoom = (f'<input type="range" id="zoom-at" min="{proto.ZOOMS[0]}" max="{proto.ZOOMS[-1]}" value="100" '
            'aria-label="Zoom, in percent"><div class="pp-stops">'
            + "".join(f'<button data-zoom="{z}">{z}</button>' for z in proto.ZOOMS) + "</div>")
    return ('<header class="top fam prototype screens"><div class="crumb" id="crumb"></div><div class="controls">'
            '<div class="playback">' + proto.toggle("pane-tog", "l", "Tray", bare=True)
            + proto.toggle("gallery-tog", "b", "Gallery", bare=True)
            + '<span class="group"><button class="btn" id="back">Back</button>'
            '<button class="btn" id="play">Play</button><button class="btn" id="next">Next</button>'
            '<button class="btn" id="speed" title="Speed">1×</button></span></div><div class="menus">'
            + menu("show", "Show", choose((v, v) for v in ("Both", "Mac", "Phone")))
            + menu("language", "Language", choose((("en", "English"), ("es", "Spanish"))))
            + menu("theme", "Theme", choose((v, v) for v in ("Light", "Dark")))
            + menu("state", "State", choose((("before", "Before"), ("after", "After"))))
            + menu("zoom", "Zoom", zoom) + menu("layout", "Layout", choose((v, v) for v in ("Row", "Column")))
            + '</div></div><button id="send" disabled>Send</button></header>\n')


TRAY = ('<aside id="rail" class="pk-pane"><div class="pk-tabs"><button data-tab="steps">Steps</button>'
        '<button data-tab="notes">Notes</button></div>'
        '<div class="pk-tab shot-list" id="steps" tabindex="0" aria-label="Journeys"></div>'
        '<div class="pk-tab notes" id="notes" hidden></div></aside>\n')
STAGE = ('<div class="shot-info" id="info"></div><div class="pp-stage pictures" id="view"></div>'
         '<div class="pp-gallery" id="gallery"></div>')


def drawn(nn: str) -> str:
    """Session NN's Screenshots tab, on the contract."""
    d = world(nn)
    s = d["shots"]
    watch = live.watch((registry.entries().get(nn) or {}).get("session_id", ""))
    # The same script with no screenshot at all, so the first one arriving reloads nothing.
    script = f'<script src="{live.src("walk-shots.js")}"></script>\n'
    if not s:
        top = page.head("shots", d["tag"], "0 of 0")
        return page.render(f"{nn}-shots", [("", watch + page.blank(NO_PICTURE if teams(nn) else "No screenshot yet")
                                            + script)], top + "<aside></aside>\n", refresh=0)
    DRAWN[nn] = {x["id"]: x["file"] for x in s}
    data = json.dumps({"journeys": sheet(nn, s), "speeds": SPEEDS, "base": BASE, "nn": nn,
                       "pic": serve.address("shots", nn) + "/pic"}).replace("</", "<\\/")
    body = watch + CSS + STAGE + f'<script type="application/json" id="shots">{data}</script>\n' + script
    return page.render(f"{nn}-shots", [("", body)], rail() + TRAY, refresh=0)


def kept(nn: str) -> list:
    """Every folder a picture of driver NN lands in, down to each look."""
    own = os.path.join(registry.folder(nn), drive.LOOKS)
    out = [own]
    for seat, _ in teams(nn):
        out += [registry.folder(seat), os.path.join(registry.folder(seat), drive.REPORTS), os.path.join(own, seat)]
        for base in looks(nn, seat):
            out += [os.path.dirname(base), base]
            for flow in registry.listing(base):
                out.append(os.path.join(base, flow))
                out += [os.path.join(base, flow, look) for look in registry.listing(os.path.join(base, flow))]
    return out


def files(nn: str) -> list:
    """Every file and folder whose write can move session NN's tab."""
    mine = registry.folder(nn)
    out = [registry.WORK, mine, drive.home(nn), os.path.join(drive.home(nn), drive.FILE),
           os.path.join(mine, TEAMS)] + kept(nn)
    for base, _ in sources(nn):
        walks = folders(base)
        out += [os.path.dirname(base), *walks, *(os.path.join(here, shot_labels.FILE) for here in walks)]
    for n in registry.entries():
        own = registry.folder(n)
        out += [os.path.join(own, registry.RECORD), os.path.join(own, plans.PLAN)]
    return list(dict.fromkeys(out))


# The tab's contract, lib/live.py's: its address, its draw, its files, and
# Send's take(). /pic/ID is no Page: each screenshot's bytes would be kept
# in the table's memory, so it rides on answer().
LIVE = live.Page(serve.address("shots", r"(\d{2})"), drawn, files=files, take=take, acts=False)
