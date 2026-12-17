"""agenda.py — my agenda's folder, one file per item, read, checked and written; its README says the shape."""

import contextlib
import fcntl
import hashlib
import json
import os
import re
import shutil
import unicodedata

import registry

FOLDER = os.path.join(registry.ROOT, ".claude", "state", "agenda")
README = "README.md"
# The README a folder with none takes, shipped with the layer.
SHIPPED = os.path.join(registry.ROOT, ".claude", "tools", "agenda-readme.md")
# Where a project names its own topics, screens and phases, beside its README.
TOPICS_FILE = "topics.json"
# Named nowhere, one topic stands in, until the project names its own.
STAND_IN = (("Behaviour", "#94a3b8"),)
POINTER = "Read README.md first. This item is part of my agenda, and mine alone."
# Names no item's file can take.
RESERVED = {"readme"}
LONGEST = 80
# A note's lines, in order. Only What is needed.
LINES = ("What", "Why", "Done when", "Mine", "Sources", "Points")
# At most this many words in one note, its Points line left uncounted.
WORDS = 60
# A What opens with one action and one size, then its object: "Fix, medium: …".
ACTIONS = ("Look at", "Verify", "Fix", "Do", "Decide")
SIZES = ("small", "medium", "large")
# A topic's colour, as the page mixes it.
COLOUR = re.compile(r"#[0-9a-fA-F]{6}")
# The lines an item's file holds between its title and its note. No item
# wears a colour, but a Colour line is read, so a check names it.
HEAD = ("Waits on", "Topics", "Phase", "Colour")
CARD = "## Card"


class Refused(Exception):
    """A write refused, with the sentence saying why."""


# ---- the project's topics ---------------------------------------------------------------

def project(folder: str = FOLDER) -> tuple:
    """`folder`'s topics.json, as (topics, screens, phases, headings, why); the stand-in when unnamed or unread."""
    path = os.path.join(folder, TOPICS_FILE)
    if not os.path.exists(path):
        return STAND_IN, (), (), {}, ""
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        topics = tuple((t["name"].strip(), t["colour"]) for t in d["topics"])
        screens = tuple(s.strip() for s in d.get("screens", []))
        phases = tuple(p.strip() for p in d.get("phases", []))
        headings = {p.strip(): h.strip() for p, h in d.get("headings", {}).items()}
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        topics, screens, phases, headings = (), (), (), {}
    if (topics and all(n and isinstance(c, str) and COLOUR.fullmatch(c) for n, c in topics) and all(screens)
            and all(phases) and len(set(phases)) == len(phases) and all(headings.values())):
        return topics, screens, phases, headings, ""
    return STAND_IN, (), (), {}, (f"{TOPICS_FILE} cannot be read: it lists one topic at least, each with a name "
                                  "and a colour as #94a3b8, then its screens' names, then its phases', each once, "
                                  "then each phase's heading.")


# The project's topics, each with its rectangle's colour; the screens an
# item's result may show on, named after its size: "Fix, medium, web app: …";
# its phases, in order, and each one's heading; and why its topics.json
# could not be read, or "".
TOPICS, SCREENS, PHASES, HEADINGS, UNREAD = project()
NAMES = tuple(name for name, _ in TOPICS)
OPENING = re.compile(rf"({'|'.join(ACTIONS)}), ({'|'.join(SIZES)})"
                     + (rf"(?:, ({'|'.join(map(re.escape, SCREENS))}))?" if SCREENS else "") + r": \S")


# ---- reading ----------------------------------------------------------------------------

def slug(name: str) -> str:
    """The file name an item's name takes: plain lowercase letters and digits, dashes between."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")[:LONGEST].rstrip("-")


def parse(text: str) -> dict:
    """One item's file as a dict; ValueError when it holds no title or no "Waits on" line."""
    lines = text.lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    pointed = bool(lines) and lines[0].strip() == POINTER
    at = next((i for i, line in enumerate(lines) if line.startswith("# ")), None)
    if at is None:
        raise ValueError("no title")
    title = lines[at][2:].strip()
    after, under, phase, colour, i = None, "", "", "", at + 1
    while i < len(lines):
        line = lines[i].strip()
        key, colon, value = line.partition(":")
        if line and not (colon and key in HEAD):
            break
        if key == "Waits on":  # file names, so a name holding a comma never breaks it
            value = value.strip()
            after = [] if value in ("", "nothing") else [v.strip() for v in value.split(",") if v.strip()]
        elif key == "Topics":
            under = value.strip()
        elif key == "Phase":
            phase = value.strip()
        elif key == "Colour":
            colour = value.strip().lower()
        i += 1
    if not title or after is None:
        raise ValueError("no title" if not title else "no Waits on line")
    card, rest = "", lines[i:]
    if CARD in (r.rstrip() for r in rest):
        cut = next(k for k, line in enumerate(rest) if line.rstrip() == CARD)
        card, rest = "\n".join(rest[cut + 1:]).strip(), rest[:cut]
    return {"title": title, "after": after, "topics": [v.strip() for v in under.split(",") if v.strip()],
            "phase": phase, "colour": colour, "note": "\n".join(rest).strip(), "card": card, "pointed": pointed}


def note_lines(note: str) -> list:
    """A note's lines, in order, as (name, text), the name "" when the line opens with none of LINES."""
    out = []
    for row in note.strip().splitlines():
        row = row.strip()
        name, colon, text = row.partition(":")
        out.append((name, text.strip()) if colon and name in LINES else ("", row))
    return out


def shape(note: str) -> str:
    """The first way a note breaks its shape, as a clause, or "" when it keeps it."""
    rows = note_lines(note)
    if not rows or rows[0][0] != "What":
        return "it opens with no What line"
    at = -1
    for name, text in rows:
        if not name:
            return f"{text[:40]!r} is no line a note holds" if text else "it holds a blank line"
        if LINES.index(name) <= at:
            return f"its {name} line comes " + ("twice" if LINES.index(name) == at else "out of order")
        if not text:
            return f"its {name} line holds nothing"
        at = LINES.index(name)
    counted = [f"{name}: {text}" for name, text in rows if name != "Points"]
    if (n := len(" ".join(counted).split())) > WORDS:
        return f"it holds {n} words, past {WORDS}"
    return ""


def action(note: str) -> str:
    """The action a note's What opens with, or "" when it opens with none."""
    rows = note_lines(note)
    m = OPENING.match(rows[0][1]) if rows and rows[0][0] == "What" else None
    return m.group(1) if m else ""


def verifies_phase(it: dict) -> bool:
    """Whether an item is its phase's Verify item, the one item keeping a card."""
    return (bool(it["phase"]) and action(it["note"]) == "Verify"
            and it["title"] == f"Verify {HEADINGS.get(it['phase']) or 'Phase ' + it['phase']}")


def size(note: str) -> str:
    """The size a note's What names, or "" when it opens with none."""
    rows = note_lines(note)
    m = OPENING.match(rows[0][1]) if rows and rows[0][0] == "What" else None
    return m.group(2) if m else ""


def opens_phase(it: dict) -> bool:
    """Whether an item is its phase's Open item: named Open and its phase's heading."""
    return bool(it["phase"]) and it["title"] == f"Open {HEADINGS.get(it['phase']) or 'Phase ' + it['phase']}"


def unreached(items: dict) -> list:
    """Each item its phase's Open item never waits on, through any chain, as (item, Open item)."""
    out = []
    for o, opener in items.items():
        if not opens_phase(opener):
            continue
        seen, todo = {o}, [o]
        while todo:
            for p in items[todo.pop()]["after"]:
                if p in items and p not in seen:
                    seen.add(p)
                    todo.append(p)
        out += [(i, o) for i, it in sorted(items.items()) if it["phase"] == opener["phase"] and i not in seen]
    return out


def start(folder: str) -> None:
    """A folder's first read: the layer's README, copied in when none is there."""
    # Linked in whole, never overwriting: any README that beat it wins.
    path = os.path.join(folder, README)
    if os.path.lexists(path):
        return
    os.makedirs(folder, exist_ok=True)
    tmp = os.path.join(folder, f".{README}.{os.getpid()}.tmp")
    shutil.copyfile(SHIPPED, tmp)
    try:
        os.link(tmp, path)
    except FileExistsError:
        pass
    finally:
        os.remove(tmp)


def read(folder: str = FOLDER) -> tuple:
    """Every item, by its file name, and the files that could not be read."""
    start(folder)
    items, broken = {}, []
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return items, broken
    for name in names:
        if name.startswith(".") or not name.endswith(".md") or name == README:
            continue
        try:
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                items[name[:-3]] = parse(f.read())
        except (OSError, UnicodeDecodeError, ValueError):
            broken.append(name)
    return items, broken


def key(folder: str = FOLDER) -> str:
    """What the folder holds now, as a short key any write moves."""
    seen = []
    try:
        for name in sorted(os.listdir(folder)):
            if not name.startswith("."):
                s = os.stat(os.path.join(folder, name))
                seen.append((name, s.st_size, s.st_mtime_ns))
    except OSError:
        pass
    return hashlib.sha1(repr(seen).encode()).hexdigest()[:12]


def topic(word: str) -> str:
    """The topic a word names, as TOPICS write it, case and dashes aside, or ""."""
    return next((name for name in NAMES if slug(name) == slug(word)), "")


def placed(it: dict) -> list:
    """An item's topics among TOPICS, in their order."""
    mine = {topic(t) for t in it["topics"]}
    return [name for name in NAMES if name in mine]


def world(folder: str = FOLDER) -> dict:
    """The agenda's items as the page draws them, each under its topics, in its phase."""
    items, broken = read(folder)
    return {"items": [{"id": i, "title": it["title"], "after": it["after"], "topics": placed(it),
                       "phase": it["phase"], "note": it["note"]} for i, it in items.items()],
            "broken": broken}


def apart(one: dict, two: dict) -> bool:
    """Whether two items sit in two phases, each naming its own."""
    return bool(one["phase"] and two["phase"] and one["phase"] != two["phase"])


# ---- the drawing's rules ----------------------------------------------------------------

def loops(items: dict) -> set:
    """Each link a hand-made loop holds, as "parent>child", met in the page's own order."""
    # Walked as the page walks it, so both leave out the same links.
    found, state = set(), {}

    def walk(i: str) -> None:
        state[i] = "walking"
        for p in items[i]["after"]:
            if p not in items:
                continue
            if state.get(p) == "walking":
                found.add(f"{p}>{i}")
            elif p not in state:
                walk(p)
        state[i] = "done"

    for i in sorted(items):
        if i not in state:
            walk(i)
    return found


def parents(items: dict, i: str, skip: set) -> list:
    return [p for p in items[i]["after"] if p in items and f"{p}>{i}" not in skip]


def columns(items: dict) -> dict:
    """Each item's column: one past the furthest item it waits on."""
    skip, out = loops(items), {}

    def column(i: str) -> int:
        if i not in out:
            out[i] = 1 + max([0] + [column(p) for p in parents(items, i, skip)])
        return out[i]

    for i in items:
        column(i)
    return out


def loop_path(items: dict, child: str, parent: str) -> list:
    """The loop a link from `parent` to `child` would close, from `child` back to itself, or []."""
    seen = set()

    def back(i: str) -> list:
        if i == child:
            return [i]
        if i in seen or i not in items:
            return []
        seen.add(i)
        for p in items[i]["after"]:
            path = back(p)
            if path:
                return path + [i]
        return []

    path = back(parent)
    return path + [child] if path else []


def waiting(items: dict, i: str) -> list:
    """The items waiting on `i`."""
    return [c for c, it in items.items() if i in it["after"]]


def moved(before: dict, after: dict, items: dict) -> list:
    """Each item whose column a write changed, as "Billing: column 4 → 5"."""
    return [f"{items[i]['title']}: column {before[i]} → {after[i]}"
            for i in sorted(after, key=lambda i: (after[i], i)) if i in before and before[i] != after[i]]


def problems(folder: str = FOLDER) -> list:
    """What a hand edit broke, one sentence each."""
    items, broken = read(folder)
    out = ([UNREAD] if UNREAD else []) + [f"{name} cannot be read." for name in broken]
    for i, it in sorted(items.items()):
        if not it["pointed"]:
            out.append(f"{i}.md does not open with the pointer line.")
        # A note written before the shape opens with no What line, and stands until next written.
        if it["note"].startswith("What:") and (why := shape(it["note"])):
            out.append(f"{i}.md's note breaks its shape: {why}.")
        for p in it["after"]:
            if p not in items:
                out.append(f"{i}.md waits on {p}, which is no item.")
            elif apart(it, items[p]):
                out.append(f"{i}.md, in phase {it['phase']}, waits on {p}.md, in phase {items[p]['phase']}.")
        if PHASES and not it["phase"]:
            out.append(f"{i}.md names no phase.")
        elif it["phase"] and it["phase"] not in PHASES:
            out.append(f"{i}.md names phase {it['phase']}, which is none of the phases"
                       + (f": {', '.join(PHASES)}." if PHASES else "."))
        if not it["topics"]:
            out.append(f"{i}.md names no topic.")
        out += [f"{i}.md names {t}, which is none of the topics." for t in it["topics"] if not topic(t)]
        if it["colour"]:
            out.append(f"{i}.md wears a colour, but an item wears none of its own.")
        if it["card"] and not verifies_phase(it):
            out.append(f"{i}.md keeps a card, and only a phase's Verify item keeps one.")
    for link in sorted(loops(items)):
        p, _, c = link.partition(">")
        out.append(f"{c}.md and {p}.md close a loop.")
    out += [f"{o}.md never waits on {i}.md: would phase {items[i]['phase']} open without it?"
            for i, o in unreached(items)]
    return out


# ---- writing ----------------------------------------------------------------------------

@contextlib.contextmanager
def locked(folder: str):
    """The folder's lock, held while one write reads and writes."""
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, ".lock"), "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def text_of(it: dict) -> str:
    head = [POINTER, "", f"# {it['title']}", "", f"Waits on: {', '.join(it['after']) or 'nothing'}",
            f"Topics: {', '.join(it['topics'])}"] + ([f"Phase: {it['phase']}"] if it["phase"] else [])
    tail = [it["note"].strip()] + ([f"{CARD}\n\n{it['card'].strip()}"] if it.get("card", "").strip() else [])
    body = "\n\n".join(t for t in tail if t)
    return "\n".join(head) + "\n" + (f"\n{body}\n" if body else "")


def _write(folder: str, i: str, it: dict) -> None:
    registry.write_whole(os.path.join(folder, f"{i}.md"), text_of(it))


def find(items: dict, name: str) -> str:
    """An item by its file name or its name, or Refused."""
    if name in items:
        return name
    if (s := slug(name)) in items:
        return s
    hit = [i for i, it in items.items() if it["title"].lower() == name.strip().lower()]
    if len(hit) == 1:
        return hit[0]
    raise Refused(f"No item is named {name!r}.")


def _free(items: dict, name: str, but: str = "") -> str:
    i = slug(name)
    if not name.strip() or not i:
        raise Refused("An item needs a name with a letter or a digit in it.")
    if i in RESERVED:
        raise Refused(f"{name!r} would be named {i}, which the folder keeps for itself.")
    if i in items and i != but:
        raise Refused(f"{name!r} would be named {i}, and {items[i]['title']!r} already is.")
    return i


def listed(words) -> str:
    """Words as a sentence lists them: "a, b or c"."""
    *rest, last = words
    return f"{', '.join(rest)} or {last}" if rest else last


def _shaped(note: str) -> str:
    """The note, each line trimmed, or Refused when it breaks its shape or opens with no action and size."""
    if why := shape(note):
        raise Refused(f"The note breaks the README's item shape: {why}.")
    if not action(note):
        raise Refused("The note's What opens with no action and size, as \"What: Fix, medium: …\". "
                      "The action is Look at, Verify, Fix, Do or Decide; the size small, medium or large."
                      + (f" A screen may follow the size: {listed(SCREENS)}." if SCREENS else ""))
    return "\n".join(row.strip() for row in note.strip().splitlines())


def topics_of(words) -> list:
    """The topics named, comma-split, in TOPICS' order, or Refused for none or one outside them."""
    named = [w.strip() for word in words for w in word.split(",") if w.strip()]
    if not named:
        raise Refused(f"An item sits under one topic at least. The topics: {', '.join(NAMES)}.")
    for word in named:
        if not topic(word):
            raise Refused(f"{word!r} is none of the topics: {', '.join(NAMES)}.")
    return placed({"topics": named})


def phase_of(word: str) -> str:
    """The phase a word names, "" with no phases, or Refused for a missing or unknown one."""
    word = (word or "").strip()
    if not PHASES:
        if word:
            raise Refused("This agenda has no phases.")
        return ""
    if word not in PHASES:
        raise Refused(f"An item sits in one phase: {listed(PHASES)}.")
    return word


def _across(child: dict, parent: dict, way: str = "") -> None:
    """Refused when the wait would join two phases, `way` naming the way through."""
    if apart(child, parent):
        raise Refused(f"{child['title']}, in phase {child['phase']}, cannot wait on {parent['title']}, in phase "
                      f"{parent['phase']}. A phase's items wait only on its own.{way}")


def _unlink_first(child: dict, parent: dict) -> str:
    return f' Unlink it first: agenda.py unlink "{child["title"]}" "{parent["title"]}".'


def _waits(items: dict, ps: list) -> str:
    return "waiting on " + ", ".join(items[p]["title"] for p in ps) + "." if ps else "waiting on nothing."


def add(folder: str, name: str, topics, after: list = (), note: str = "", phase: str = "",
        before: list = ()) -> list:
    """A new item under `topics`, in `phase`, waiting on `after`, each of `before` waiting on it."""
    # Held to the README's "What enters it": no small item, and none its phase would open without.
    with locked(folder):
        items, _ = read(folder)
        i = _free(items, name)
        tops = topics_of(topics)
        note = _shaped(note)
        if size(note) == "small":
            raise Refused("A small item never enters my agenda: one session, under an hour. A session does it at "
                          "once. Otherwise `note` folds it into the milestone it serves. Serving none, it is dropped.")
        it = {"title": name.strip(), "after": [], "topics": tops, "colour": "", "note": note, "pointed": True,
              "phase": phase_of(phase), "card": ""}
        for p in after:
            p = find(items, p)
            _across(it, items[p])
            if p not in it["after"]:
                it["after"].append(p)
        waiters = []
        for c in before:
            c = find(items, c)
            _across(items[c], it)
            if c not in waiters:
                waiters.append(c)
        after_it = {**items, i: it, **{c: {**items[c], "after": items[c]["after"] + [i]} for c in waiters}}
        if why := loops(after_it):
            p, _, c = sorted(why)[0].partition(">")
            raise Refused(f"{after_it[c]['title']} and {after_it[p]['title']} would close a loop.")
        for j, o in unreached(after_it):
            if j == i:
                raise Refused(f"{after_it[o]['title']} would never wait on {it['title']}. Would phase {it['phase']} "
                              "open without it? Then it never enters: a session does it at once, or it is dropped. "
                              "Otherwise name what waits on it, as --before ITEM.")
        _write(folder, i, it)
        for c in waiters:
            _write(folder, c, after_it[c])
        items = after_it
        return [f"Added {it['title']} as {i}.md, under {', '.join(tops)}"
                + (f", in phase {it['phase']}" if it["phase"] else "") + f", {_waits(items, it['after'])}"
                + (" Now waiting on it: " + ", ".join(items[c]["title"] for c in waiters) + "." if waiters else "")]


def set_topics(folder: str, item: str, topics) -> list:
    """`item`'s topics, replaced by `topics`."""
    with locked(folder):
        items, _ = read(folder)
        i = find(items, item)
        tops = topics_of(topics)
        if tops == items[i]["topics"]:
            raise Refused(f"{items[i]['title']} already sits under {', '.join(tops)}.")
        items[i]["topics"] = tops
        _write(folder, i, items[i])
        return [f"{items[i]['title']} now sits under {', '.join(tops)}."]


def link(folder: str, item: str, parent: str) -> list:
    """`item` now waits on `parent` too."""
    with locked(folder):
        items, _ = read(folder)
        c, p = find(items, item), find(items, parent)
        if p in items[c]["after"]:
            raise Refused(f"{items[c]['title']} already waits on {items[p]['title']}.")
        _across(items[c], items[p])
        path = loop_path(items, c, p)
        if path:
            raise Refused("That link would close a loop: " + " → ".join(items[x]["title"] for x in path)
                          + ". Propose one item both share, and hang both on it.")
        before = columns(items)
        items[c]["after"].append(p)
        _write(folder, c, items[c])
        return [f"{items[c]['title']} now waits on {items[p]['title']}."] + moved(before, columns(items), items)


def unlink(folder: str, item: str, parent: str) -> list:
    """`item` no longer waits on `parent`."""
    with locked(folder):
        items, _ = read(folder)
        c, p = find(items, item), find(items, parent)
        if p not in items[c]["after"]:
            raise Refused(f"{items[c]['title']} does not wait on {items[p]['title']}.")
        before = columns(items)
        items[c]["after"].remove(p)
        _write(folder, c, items[c])
        return [f"{items[c]['title']} no longer waits on {items[p]['title']}."] + moved(before, columns(items), items)


def rename(folder: str, item: str, name: str) -> list:
    """`item` takes a new name, and its file the name's."""
    # Every waiter rewritten first, the old file deleted last, so no wait is ever lost.
    with locked(folder):
        items, _ = read(folder)
        old = find(items, item)
        new = _free(items, name, but=old)
        was = items[old]["title"]
        items[old]["title"] = name.strip()
        _write(folder, new, items[old])
        if new != old:
            for i, it in items.items():
                if old in it["after"]:
                    it["after"] = [new if p == old else p for p in it["after"]]
                    _write(folder, new if i == old else i, it)
            os.remove(os.path.join(folder, f"{old}.md"))
        return [f"{was} is now {name.strip()}, in {new}.md."]


def set_phase(folder: str, item: str, phase: str) -> list:
    """`item` moves to `phase`, refused while a wait would join two phases."""
    with locked(folder):
        items, _ = read(folder)
        i = find(items, item)
        to = phase_of(phase)
        if to == items[i]["phase"]:
            raise Refused(f"{items[i]['title']} already sits in phase {to}.")
        moving = {**items[i], "phase": to}
        for p in items[i]["after"]:
            if p in items:
                _across(moving, items[p], _unlink_first(moving, items[p]))
        for c in waiting(items, i):
            _across(items[c], moving, _unlink_first(items[c], moving))
        items[i] = moving
        _write(folder, i, moving)
        return [f"{moving['title']} now sits in phase {to}."]


def set_note(folder: str, item: str, note: str) -> list:
    """`item`'s note, replaced whole, its card kept."""
    with locked(folder):
        items, _ = read(folder)
        i = find(items, item)
        items[i]["note"] = _shaped(note)
        _write(folder, i, items[i])
        return [f"{items[i]['title']}'s note is written."]


def down(folder: str, item: str) -> list:
    """`item`, dealt with, comes down, its waiters handed what it waited on."""
    # Waiters rewritten first, its file deleted last, so no wait is lost.
    with locked(folder):
        items, _ = read(folder)
        i = find(items, item)
        ups = [p for p in items[i]["after"] if p in items]
        before = columns(items)
        freed, handed = [], []
        for c in waiting(items, i):
            it = items[c]
            it["after"] = [p for p in it["after"] if p != i] + [p for p in ups if p not in it["after"]]
            _write(folder, c, it)
            if not it["after"]:
                freed.append(it["title"])
            elif ups:
                handed.append(it["title"])
        title = items.pop(i)["title"]
        os.remove(os.path.join(folder, f"{i}.md"))
        said = [f"{title} came down."]
        if handed:
            said.append(f"Now waiting on {', '.join(items[p]['title'] for p in ups)}: {', '.join(handed)}.")
        if freed:
            said.append("Now waiting on nothing, out of their topics' rectangles: " + ", ".join(freed) + ".")
        return said + moved(before, columns(items), items)
