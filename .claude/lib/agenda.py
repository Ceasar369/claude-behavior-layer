"""agenda.py — my agenda's folder: read, checked and written.

The agenda is mine alone: what I want worked on or set aside, and what
waits on what. Its folder, .claude/state/agenda/, holds README.md, which
says what the agenda is and is not, and one file per item. A folder with
no README takes the layer's, tools/agenda-readme.md, at its first read.
One already there is never overwritten.

Its topics, TOPICS, in their order, are rectangles down the chart's first
column, each wearing its own colour. They are headings, never items, and
never come down. A project names them in the folder's topics.json, each
with its colour, and the screens an item may name beside them:

    {"topics": [{"name": "Web app", "colour": "#2dd4bf"},
                {"name": "Behaviour", "colour": "#94a3b8"}],
     "screens": ["web app", "demo"]}

Named nowhere, Behaviour stands in alone, and no item names a screen. A
topics.json that cannot be read gives the same, and the check says why.
Both are read once, from the project's own folder, when this is imported.

A project may split its agenda into phases, PHASES, named there too, in
order, as "phases": ["1", "2"]. Every item then names one on a "Phase"
line under its "Topics" line, and no wait joins two phases: a write
refuses one, and the check names any. The page draws each phase as its
own chart, under its heading, HEADINGS, as "headings": {"1": "Phase 1:
Launch"}, or "Phase 1" when none is named. Named nowhere, the agenda has
no phase, and no item names one.

Every item names its topics, one or more of them, on a "Topics" line
under its "Waits on" line:

    Read README.md first. This item is part of my agenda, and mine alone.

    # Reports kept after a crash

    Waits on: panes-closed-on-crash
    Topics: Behaviour

    What: Fix, small: keep a session's report when its pane crashes.
    Why: until then, the handover's "Nothing you said is lost." is not true.
    Done when: a crashed pane's report reaches its successor, as the handover says.
    Sources: .claude/skills/session-report/SKILL.md

"Waits on" lists file names, so a name holding a comma never breaks it.
An item's column is one past the furthest item it waits on.

Every line keeps its meaning: the items most on the left are dealt with
first. An item waiting on nothing comes out of each of its topics'
rectangles; one waiting on other items comes out of them alone. An item
wears no colour of its own. The page draws the colours.

Its note runs What, Why, Done when, Mine and Sources, each on one line,
once at most, 60 words in all. Only What is needed. A write refuses a
note breaking that shape. A note written before the shape opens with no
What line, and stands until a session next writes it.

Its What opens with its action and its size, as "Fix, small: …". The
action is Look at, Verify, Fix, Do or Decide; the size small, medium or
large. After its size, an item whose result shows on a screen names it,
one of SCREENS, as "Fix, small, web app: …". A write refuses any other
opening.

A flow is a kind of item: one thing someone starts, examined, ruled and
built. Its topic is its group, one of the groups the folder's
topics.json names, as "groups": [{"name": "M8 Sign-up"}], read from the
folder in use. Its What opens with Build, and it sits in the first phase,
always. A group's name may hold a comma: a flow sits under one group, and
its Topics line reads whole. Two lines follow its Topics and Phase lines:
"State:", open, ruled or built, and "Questions:", each open question by its number, a
blocking one followed by "blocks", as "Questions: 5 blocks · 6", or
"none". Under its note, any length, each in its own section:

    ## Question 5 · blocks · open · 2026-11-21 · from send-a-welcome-email     its Until: line, then its Ended: line
    ## Rule 1 · proposed · question 5 · 01:64     its Unagreed: lines, then its Test: and Passing: once built
    ## Later · 2026-11-21 · review-a-large-upload     a part answered as all Phase 2, and its item
    ## Stop · 2026-11-21     its Where:, Reads: and Lifts: lines
    ## Reopened · 2026-11-21 · by send-a-welcome-email     its reason
    ## Places     one verdict per place of its card, kept as it is built
    ## Card     the card, as written, to the file's end

A place is each line under its card's "Every place this flow shows",
named by its words before their first colon, as "Docs page". A flow is
built only with one verdict for each: "Place: Docs page · right", "· none",
or "· fixed · what it does now". Each build asks them all again.

The groups run in topics.json's order, my one order: nothing computes
another. Four groups, or flows, at most, are marked now, as "now":
[{"group": "M9 Log-out"}, {"flow": "its-file-name"}], by the thinker
starting each; each after the first only once the group topics.json names as
"second" is ruled. A group is free when not ruled, not marked now, and
each group it rests on, holding a flow it waits on at any depth, is
ruled; a mark is refused while an earlier free group waits. A now mark
lifts when its last flow reads ruled. One group reads building, as
"building": {"group": "S1 Operations"}, marked by the session starting
its drive; its last flow built lifts it. A group is done when it holds a
flow and each reads built; building while marked so; ruled when each reads
ruled or built; next is the first group, in the order, none of these
nor now; later is every other.

A group is held while an open blocking question, raised reviewing a flow
of another group, sits on one of its flows. Ruled groups wait their turn
to build, in the order; a held one steps aside, and the next takes its
turn. A build mark is refused for a held group, naming its question, and
while an earlier group waits in turn. progress() reads where each group
stands in this double run, for the page.

A phase's Verify item, a plain item named Verify and its phase's
heading, as "Verify Phase 1: First Launch", its What opening with
Verify, keeps a card under its note too. No other plain item keeps one.

A question waits, or blocks its flow from being ruled. A rule answers a
question, from its source, a session's turn or a wave's item as 01:64;
it reads proposed until it is agreed. A finished question ends instead,
reading ended, its ending kept under it, as "Ended: 02:71 · its ending".
An open one may name the step it waits on, as "Until: 02:71 · the
deploy". Both work on a built flow, as a question's rewording, a fact
line's correction, the login words' swap and a part answered as all
Phase 2 from a set in my references do; no other write does.
The swap changes the old login words alone, sign in to log in, in every
part of a flow but its title, and no state. A fact line is one line
of its card, named by its label, as "Tests"; never a rule, but the file
its Test line names, which is a fact too. A flow is
built only once each open question names its step. A proposed rule may
be reworded; a
ruled one reads proposed again when unagreed on my word, as "Unagreed:
01:70 · its reason". A flow moves open → ruled → built,
and back to open on a reopening. A reopening names its cause, the flow
or the set in my references that caused it, as
"outside-documents/its-folder", and each other flow of its group,
touched or untouched; each touched flow reopens with it. It never comes
down.

Every write takes the folder's lock, writes a temporary file, then swaps
it in, so 1100 never reads half a file. A link that would close a loop is
refused, with the loop's whole path.

An item coming down hands what waited on it to what it waited on, so no
wait is lost.

Every tool reading the agenda reads it here, once.

Imported, never run.
"""

import contextlib
import datetime
import fcntl
import hashlib
import json
import os
import re
import shutil
import unicodedata

import project
import registry
import sentences
import waves

FOLDER = os.path.join(registry.ROOT, ".claude", "state", "agenda")
# My references, where a set that caused a reopening sits, by its path there.
REFERENCES = project.REFERENCES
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
LINES = ("What", "Why", "Done when", "Mine", "Sources")
# At most this many words in one note, every word counted.
WORDS = 60
# A What opens with one action and one size, then its object: "Fix, small: …".
# Build is a flow's action, and a flow's alone.
BUILD = "Build"
PLAIN = ("Look at", "Verify", "Fix", "Do", "Decide")
ACTIONS = PLAIN + (BUILD,)
SIZES = ("small", "medium", "large")
# A topic's colour, as the page mixes it.
COLOUR = re.compile(r"#[0-9a-fA-F]{6}")
# The lines an item's file holds between its title and its note. No item
# wears a colour, but a Colour line is read, so a check names it. State and
# Questions are a flow's alone.
HEAD = ("Waits on", "Topics", "Phase", "Colour", "State", "Questions")
# A flow's states, in the order it moves through them.
STATES = ("open", "ruled", "built")
# A flow's sections, each opening with its own line, as the docstring shows.
QUESTION = re.compile(r"## Question (\d+) · (blocks|waits) · (open|answered|ended) · (\S+) · from (\S+)")
# A question keeps, under its text, its ending once ended, and the step it
# waits on while open, each with its source.
ENDED = re.compile(r"Ended: (\S+) · (.+)")
UNTIL = re.compile(r"Until: (\S+) · (.+)")
RULE = re.compile(r"## Rule (\d+) · (proposed|ruled) · question (\d+) · (\S+)")
# A rule unagreed on my word keeps, under its text, where I said it and why.
UNAGREED = re.compile(r"Unagreed: (\S+) · (.+)")
# The lines a rule's section keeps apart from its text.
KEPT = ("Unagreed:", "Test:", "Passing:")
LATER = re.compile(r"## Later · (\S+) · (\S+)")
STOP = re.compile(r"## Stop · (\S+)")
REOPENED = re.compile(r"## Reopened · (\S+) · by (\S+)")
# A reopening's line for another flow of its group: "FLOW · touched · why".
TOUCH = re.compile(r"(?:- )?(.+?) · (touched|untouched) · (.+)")
PLACES = "## Places"
CARD = "## Card"
# The card's line its places sit under, each one step further in.
PLACE_HEAD = "Every place this flow shows"
# A place's verdicts. Only a fixed one says what it does now.
VERDICTS = ("right", "fixed", "none")
PLACE = "Place:"
# The README's heading over my standing rules, each "27. Its text. (its source)".
STANDING = "## My standing rules"
# Where a flow's sections name another item by its file name.
REFS = (("questions", "by"), ("reopened", "by"), ("later", "item"))
# The lines a stop holds, each once.
STOP_LINES = ("Where", "Reads", "Lifts")
# A rule's source: a session, then its turn or its wave's item.
SOURCE = re.compile(r"(\d{2}):(\d+)")
# A flow's rule says how the thing works, never who rules it. Words inside
# double quotes, the words a person reads on a screen, never count.
FIRST_PERSON = re.compile(r"\b(i|my|me)\b", re.I)


class Refused(Exception):
    """A write refused, with the sentence saying why."""


# ---- the project's topics ---------------------------------------------------------------

def project(folder: str = FOLDER) -> tuple:
    """The topics a project names in `folder`'s topics.json, each as (name,
    colour), in order, the screens an item may name, its phases, and their
    headings, as (topics, screens, phases, headings, why). Named nowhere,
    the stand-in, no screen, no phase and no heading, and why is "". A file
    that cannot be read gives the same, and why says so."""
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
# item's result may show on, named after its size: "Fix, small, web app: …";
# its phases, in order, and each one's heading; and why its topics.json
# could not be read, or "".
TOPICS, SCREENS, PHASES, HEADINGS, UNREAD = project()
NAMES = tuple(name for name, _ in TOPICS)
OPENING = re.compile(rf"({'|'.join(ACTIONS)}), ({'|'.join(SIZES)})"
                     + (rf"(?:, ({'|'.join(map(re.escape, SCREENS))}))?" if SCREENS else "") + r": \S")
# A flow's phase: the first, always.
FIRST = PHASES[0] if PHASES else ""


def groups(folder: str = FOLDER) -> tuple:
    """The groups `folder`'s topics.json names, each as (name, colour), in
    order, colour "" when none is named, and why they could not be read,
    or "". A flow's topic is one of them. Read from the folder in use, so
    a test's folder holds its own."""
    path = os.path.join(folder, TOPICS_FILE)
    try:
        with open(path, encoding="utf-8") as f:
            found = json.load(f).get("groups", [])
        out = tuple((g["name"].strip(), g.get("colour", "")) for g in found)
    except FileNotFoundError:
        return (), ""
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        out = None
    if out is not None and all(n and (c == "" or (isinstance(c, str) and COLOUR.fullmatch(c))) for n, c in out):
        return out, ""
    return (), f"{TOPICS_FILE}'s groups cannot be read: each holds a name, and may hold a colour as #94a3b8."


# ---- reading ----------------------------------------------------------------------------

def slug(name: str) -> str:
    """The file name an item's name takes: plain letters and digits,
    lowercase, dashes between, 80 at most."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")[:LONGEST].rstrip("-")


def card_places(card: str) -> list:
    """The places a card lists, in its order: each line one step in under
    its "Every place this flow shows" line, named by its words before their
    first colon. A card with no such line lists none."""
    lines = card.splitlines()
    at = next((k for k, line in enumerate(lines) if PLACE_HEAD in line), None)
    if at is None:
        return []
    depth = len(lines[at]) - len(lines[at].lstrip())
    out, step = [], None
    for line in lines[at + 1:]:
        if not line.strip():
            continue
        d = len(line) - len(line.lstrip())
        if d <= depth:
            break
        step = d if step is None else step
        if d == step and line.lstrip().startswith("- "):
            out.append(line.strip()[2:].partition(":")[0].strip())
    return out


def place_line(text: str, names: list) -> dict:
    """One verdict, from the words after "Place:", as {"place", "verdict",
    "now"}. Its place is the card's longest name it opens with, so a name
    holding " · " reads whole; else its words before the first " · "."""
    text = text.strip()
    hit = next((n for n in sorted(names, key=len, reverse=True) if text == n or text.startswith(n + " · ")), None)
    if hit is None:
        hit, _, rest = text.partition(" · ")
    else:
        rest = text[len(hit):].removeprefix(" · ")
    verdict, _, now = rest.partition(" · ")
    return {"place": hit.strip(), "verdict": verdict.strip(), "now": now.strip()}


def place_text(p: dict) -> str:
    """A verdict, as its line writes it."""
    return f"{PLACE} {p['place']} · {p['verdict']}" + (f" · {p['now']}" if p["now"] else "")


def sections(lines: list) -> dict:
    """A flow's sections, from the lines under its note, as {"questions",
    "rules", "later", "stops", "reopened", "places", "card", "unread"}: each
    section a dict, the card its text, and unread each section line no flow
    keeps, or a Places line that is no verdict."""
    flow = {"questions": [], "rules": [], "later": [], "stops": [], "reopened": [], "places": [], "card": "",
            "unread": []}
    heads = [i for i, line in enumerate(lines) if line.startswith("## ")]
    names = next((card_places("\n".join(lines[at + 1:])) for at in heads if lines[at].rstrip() == CARD), [])
    for k, at in enumerate(heads):
        head = lines[at].rstrip()
        if head == CARD:
            flow["card"] = "\n".join(lines[at + 1:]).strip()
            break
        body = [b.rstrip() for b in lines[at + 1:heads[k + 1] if k + 1 < len(heads) else len(lines)]]
        text = "\n".join(body).strip()
        fields = {n: v.strip() for n, _, v in (b.partition(":") for b in body) if n in ("Test", "Passing") + STOP_LINES}
        if head == PLACES:
            for b in filter(str.strip, body):
                if b.startswith(PLACE):
                    flow["places"].append(place_line(b[len(PLACE):], names))
                else:
                    flow["unread"].append(f"{PLACES} · {b.strip()}")
        elif m := QUESTION.fullmatch(head):
            kept = {name: {"source": k[1], "text": k[2]} for name, pat in (("ending", ENDED), ("until", UNTIL))
                    for b in body if (k := pat.fullmatch(b))}
            said = "\n".join(b for b in body if not (ENDED.fullmatch(b) or UNTIL.fullmatch(b))).strip()
            flow["questions"].append({"n": int(m[1]), "blocks": m[2] == "blocks", "open": m[3] == "open",
                                      "date": m[4], "by": m[5], "text": said, "ended": m[3] == "ended",
                                      "ending": kept.get("ending"), "until": kept.get("until")})
        elif m := RULE.fullmatch(head):
            said = "\n".join(b for b in body if not b.startswith(KEPT)).strip()
            unagreed = [{"source": u[1], "reason": u[2]} for b in body if (u := UNAGREED.fullmatch(b))]
            flow["rules"].append({"n": int(m[1]), "status": m[2], "question": int(m[3]), "source": m[4],
                                  "text": said, "test": fields.get("Test", ""), "passing": fields.get("Passing", ""),
                                  "unagreed": unagreed})
        elif m := LATER.fullmatch(head):
            flow["later"].append({"date": m[1], "item": m[2], "text": text})
        elif m := STOP.fullmatch(head):
            flow["stops"].append({"date": m[1], **{n.lower(): fields.get(n, "") for n in STOP_LINES}})
        elif m := REOPENED.fullmatch(head):
            flow["reopened"].append({"date": m[1], "by": m[2], "reason": text})
        else:
            flow["unread"].append(head)
    return flow


def parse(text: str) -> dict:
    """One item's file, as {"title", "after", "topics", "phase", "colour",
    "state", "asked", "note", "flow", "card", "pointed"}: its topics as its
    Topics line writes them, its phase "" when it names none. A flow's
    state is its State line, asked its Questions line as written, and flow
    its sections, its card among them; a plain item's state and asked are
    "", its flow None, and card the text under its "## Card" line, or "".
    A flow's Topics line is its one group, read whole, so a group's name may
    hold a comma.
    Raises ValueError when it holds no title or no "Waits on" line."""
    lines = text.lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    pointed = bool(lines) and lines[0].strip() == POINTER
    at = next((i for i, line in enumerate(lines) if line.startswith("# ")), None)
    if at is None:
        raise ValueError("no title")
    title = lines[at][2:].strip()
    after, under, phase, colour, state, asked, i = None, "", "", "", "", "", at + 1
    while i < len(lines):
        line = lines[i].strip()
        key, colon, value = line.partition(":")
        if line and not (colon and key in HEAD):
            break
        if key == "Waits on":
            value = value.strip()
            after = [] if value in ("", "nothing") else [v.strip() for v in value.split(",") if v.strip()]
        elif key == "Topics":
            under = value.strip()
        elif key == "Phase":
            phase = value.strip()
        elif key == "Colour":
            colour = value.strip().lower()
        elif key == "State":
            state = value.strip()
        elif key == "Questions":
            asked = value.strip()
        i += 1
    if not title or after is None:
        raise ValueError("no title" if not title else "no Waits on line")
    topics = ([under] if under else []) if state else [v.strip() for v in under.split(",") if v.strip()]
    flow, card = None, ""
    rest = lines[i:]
    if state:
        cut = next((k for k, line in enumerate(rest) if line.startswith("## ")), len(rest))
        flow, rest = sections(rest[cut:]), rest[:cut]
    elif CARD in (r.rstrip() for r in rest):
        cut = next(k for k, line in enumerate(rest) if line.rstrip() == CARD)
        card, rest = "\n".join(rest[cut + 1:]).strip(), rest[:cut]
    note = "\n".join(rest).strip()
    return {"title": title, "after": after, "topics": topics, "phase": phase, "colour": colour,
            "state": state, "asked": asked, "note": note, "flow": flow, "card": card, "pointed": pointed}


def note_lines(note: str) -> list:
    """A note's lines, in order, as (name, text). The name is What, Why,
    Done when, Mine or Sources when the line opens with it and a colon;
    otherwise it is "", and the text is the whole line."""
    out = []
    for row in note.strip().splitlines():
        row = row.strip()
        name, colon, text = row.partition(":")
        out.append((name, text.strip()) if colon and name in LINES else ("", row))
    return out


def shape(note: str) -> str:
    """The first way a note breaks its shape, as a clause, or "" when it
    keeps it: What first, then Why, Done when, Mine and Sources, each on
    one line, once at most, holding words, 60 words in all."""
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
    if (n := len(note.split())) > WORDS:
        return f"it holds {n} words, past {WORDS}"
    return ""


def action(note: str) -> str:
    """The action a note's What opens with, or "" when it opens with none."""
    rows = note_lines(note)
    m = OPENING.match(rows[0][1]) if rows and rows[0][0] == "What" else None
    return m.group(1) if m else ""


def verifies_phase(it: dict) -> bool:
    """Whether a plain item is its phase's Verify item: named Verify
    and its phase's heading, its What opening with Verify."""
    return (not it.get("state") and bool(it["phase"]) and action(it["note"]) == "Verify"
            and it["title"] == f"Verify {HEADINGS.get(it['phase']) or 'Phase ' + it['phase']}")


def size(note: str) -> str:
    """The size a note's What names, or "" when it opens with none."""
    rows = note_lines(note)
    m = OPENING.match(rows[0][1]) if rows and rows[0][0] == "What" else None
    return m.group(2) if m else ""


def opens_phase(it: dict) -> bool:
    """Whether a plain item is its phase's Open item: named Open and its
    phase's heading. The README's launch-phase-1 is Phase 1's."""
    return (not it.get("state") and bool(it["phase"])
            and it["title"] == f"Open {HEADINGS.get(it['phase']) or 'Phase ' + it['phase']}")


def unreached(items: dict) -> list:
    """Each plain item its phase's Open item never waits on, through any
    chain of waits, as (item, Open item). A phase with no Open item holds
    none: nothing there says what the phase needs to end."""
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
        out += [(i, o) for i, it in sorted(items.items())
                if not it.get("state") and it["phase"] == opener["phase"] and i not in seen]
    return out


def asked_line(flow: dict) -> str:
    """A flow's Questions line: each open question by its number, a
    blocking one followed by "blocks", or "none"."""
    return " · ".join(f"{q['n']} blocks" if q["blocks"] else str(q["n"])
                      for q in flow["questions"] if q["open"]) or "none"


def question_state(q: dict) -> str:
    """A question's state, as its section's line writes it: open, answered
    by a rule, or ended with its ending."""
    return "open" if q["open"] else "ended" if q.get("ended") else "answered"


def start(folder: str) -> None:
    """A folder's first read: the layer's README, copied in when none is
    there. One already there is never overwritten: the copy is linked in
    whole, and any README that beat it wins."""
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
    """Every item, by its file name, and the files that could not be read.
    The README and hidden files are no items. A folder with no README
    first takes the layer's."""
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
    """What the folder holds now, as a short key: every file's name, size
    and time. Any write moves it."""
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
    """The topic a word names, as TOPICS write it, or "" when it names
    none: "side project" and "side-project" both name Side project."""
    return next((name for name in NAMES if slug(name) == slug(word)), "")


def group(word: str, folder: str = FOLDER) -> str:
    """The group a word names, as topics.json writes it, or "" when it
    names none: "M8 Sign-up", "m8-sign-up" and "M8" all name M8 Sign-up."""
    named = [name for name, _ in groups(folder)[0]]
    return next((name for name in named if slug(name) == slug(word) or slug(name.split()[0]) == slug(word)), "")


def placed(it: dict, folder: str = FOLDER) -> list:
    """An item's topics among TOPICS, in their order; a flow's, its groups
    among the folder's."""
    if it.get("state"):
        mine = {group(t, folder) for t in it["topics"]}
        return [name for name, _ in groups(folder)[0] if name in mine]
    mine = {topic(t) for t in it["topics"]}
    return [name for name in NAMES if name in mine]


def world(folder: str = FOLDER) -> dict:
    """The agenda's items as the page draws them, each under its topics,
    in its phase, a flow with its state, its number and its sections; then
    the groups, in order; then where they stand, as progress() reads it."""
    items, broken = read(folder)
    return {"items": [{"id": i, "title": it["title"], "after": it["after"], "topics": placed(it, folder),
                       "phase": it["phase"], "note": it["note"], "state": it["state"], "flow": it["flow"],
                       **({"number": number(it["flow"]["card"])} if it["state"] else {})}
                      for i, it in items.items()],
            "groups": [{"name": name, "colour": colour} for name, colour in groups(folder)[0]],
            "progress": progress(folder, items),
            "broken": broken}


def number(card: str) -> str:
    """A flow's number, as its card's "### 46 · …" line gives it, or ""."""
    m = re.search(r"^### (\d+) · ", card, re.M)
    return m.group(1) if m else ""


# ---- the groups' order, the now marks and the build mark ----------------------------------

NOW = "now"
BUILDING = "building"
# The group whose ruling lets a second group be marked now, as "second": "M2".
SECOND = "second"
# Groups marked now at once, at most.
AT_ONCE = 4
# A group's marks, as the page and groups name them.
MARKS = ("done", "building", "ruled", "now", "next", "later")


def code(name: str) -> str:
    """A group's code, its name's first word: "M9" of "M9 Log-out"."""
    return name.split()[0] if name.split() else ""


def _key(folder: str, key: str):
    """One key of topics.json, or None when it is missing or unreadable."""
    try:
        with open(os.path.join(folder, TOPICS_FILE), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    return d.get(key) if isinstance(d, dict) else None


def _one(m) -> dict:
    """A mark as {"group": NAME} or {"flow": FILE}, or {} when it is neither."""
    if isinstance(m, dict) and len(m) == 1 and next(iter(m)) in ("group", "flow") and isinstance(next(iter(m.values())), str):
        return m
    return {}


def marks(folder: str = FOLDER) -> list:
    """The now marks topics.json keeps, in a list, each {"group": NAME} or
    {"flow": FILE}."""
    m = _key(folder, NOW)
    return [x for x in map(_one, m if isinstance(m, list) else []) if x]


def marked(folder: str = FOLDER) -> dict:
    """The build mark topics.json keeps, {"group": NAME} or {"flow": FILE},
    or {} when none is kept or it cannot be read."""
    return _one(_key(folder, BUILDING))


def ruled_group(items: dict, under: list) -> bool:
    """Whether a group holding flows has each read ruled or built."""
    return bool(under) and all(items[i]["state"] in ("ruled", "built") for i in under)


def by_group(folder: str, items: dict) -> dict:
    """Each group's flows, by group name, each list by its cards' numbers,
    then by title."""
    out = {name: [] for name, _ in groups(folder)[0]}
    for i, it in items.items():
        for g in placed(it, folder) if it["state"] else ():
            out[g].append(i)
    for under in out.values():
        under.sort(key=lambda i: (int(number(items[i]["flow"]["card"]) or 10 ** 9), items[i]["title"].lower()))
    return out


def flows_of(items: dict, name: str, folder: str = FOLDER) -> list:
    """One group's flows, as by_group() orders them."""
    return by_group(folder, items).get(name, [])


def _standing(folder: str, items: dict, m: dict, done_when: tuple) -> dict:
    """A mark as it stands, as {"group", "flow"}, flow "" for a group's, or
    {} when it names nothing, or each flow it marks reads a state of
    `done_when`."""
    if "flow" in m:
        it = items.get(m["flow"])
        if not it or not it["state"] or it["state"] in done_when or not placed(it, folder):
            return {}
        return {"group": placed(it, folder)[0], "flow": m["flow"]}
    name = group(m.get("group", ""), folder) if m.get("group") else ""
    under = flows_of(items, name, folder) if name else []
    if not under or all(items[i]["state"] in done_when for i in under):
        return {}
    return {"group": name, "flow": ""}


def now_of(folder: str, items: dict) -> list:
    """The now marks as they stand, each {"group", "flow"}: a mark follows
    the thinking alone, so one whose flows all read ruled or built stands
    no more."""
    return [s for m in marks(folder) if (s := _standing(folder, items, m, ("ruled", "built")))]


def building_of(folder: str, items: dict) -> dict:
    """The build mark as it stands, as {"group", "flow"}, or {} once each
    flow it marks reads built."""
    return _standing(folder, items, marked(folder), ("built",))


def needs(folder: str, items: dict, under: list) -> list:
    """The groups flows `under` rest on, in topics.json's order: each group
    holding a flow they wait on, at any depth, outside them."""
    seen, todo, theirs = set(), [p for i in under for p in items[i]["after"]], set()
    while todo:
        p = todo.pop()
        if p in seen or p not in items:
            continue
        seen.add(p)
        todo += items[p]["after"]
        if items[p]["state"] and p not in under:
            theirs.update(placed(items[p], folder))
    return [name for name, _ in groups(folder)[0] if name in theirs]


def _holds(items: dict, every: dict) -> tuple:
    """Each group's holds, then what its flows raised, by group name. A hold
    is an open blocking question on one of its flows, raised reviewing a
    flow of another group; raised is each open question its flows raised on
    another group's flow. Each reads {"flow", "number", "title", "question",
    "by", "from", "to"}: the asked flow, its question, the raising flow, and
    the raising and the asked groups' codes."""
    of = {i: name for name, under in every.items() for i in under}
    held, raised = {name: [] for name in every}, {name: [] for name in every}
    for name, under in every.items():
        for i in under:
            for q in items[i]["flow"]["questions"]:
                src = of.get(q["by"], "")
                if not q["open"] or not src or src == name:
                    continue
                one = {"flow": i, "number": number(items[i]["flow"]["card"]), "title": items[i]["title"],
                       "question": q["n"], "by": q["by"], "from": code(src), "to": code(name)}
                raised[src].append(one)
                if q["blocks"]:
                    held[name].append(one)
    return held, raised


def _in_turn(items: dict, under: list, held: list) -> bool:
    """Whether a group waits its turn to build: ruled, not done, not held."""
    return ruled_group(items, under) and not all(items[i]["state"] == "built" for i in under) and not held


def progress(folder: str = FOLDER, items: dict = None) -> dict:
    """Where the groups stand, in topics.json's order: each group's place,
    code, name, flows, how many read ruled or built, how many built, its
    mark, done, building, ruled, now, next or later, its holds and what its
    flows raised; then where it stands in the double run, as `stands`:

      done, building    as its mark reads
      turn              ruled and waiting, its `turn` 1, 2 and on, in the order
      aside             ruled and waiting, but held: it steps aside
      line              thought on `line` 1 or 2
      start             free for `line`, which a thinker may take now
      next              free, for the next line to free
      ready             free, after the next
      later             resting on a group not yet ruled, the last as `after`

    Then the marks now, each with its flow's number when it marks a flow;
    the build mark; the group next, as the mark reads it; each line, what it
    holds or may start, or closed until the second group is ruled; the
    turns, the groups aside, what I may start, each hold to answer, and
    the group the next line to free takes, as `then`."""
    if items is None:
        items, _ = read(folder)
    now, build = now_of(folder, items), building_of(folder, items)
    out, nxt = [], ""
    every = by_group(folder, items)
    held, raised = _holds(items, every)
    for place, (name, colour) in enumerate(groups(folder)[0], 1):
        under = every[name]
        built_ = sum(items[i]["state"] == "built" for i in under)
        mark = ("done" if under and built_ == len(under) else "building" if name == build.get("group") else
                "ruled" if ruled_group(items, under) else "now" if any(name == n["group"] for n in now) else
                "later" if nxt else "next")
        nxt = nxt or (code(name) if mark == "next" else "")
        out.append({"place": place, "code": code(name), "name": name, "title": name[len(code(name)):].strip(),
                    "colour": colour, "flows": under, "built": built_, "total": len(under), "mark": mark,
                    "ruled": sum(items[i]["state"] in ("ruled", "built") for i in under),
                    "held": held[name], "raised": raised[name], "turn": 0, "line": 0, "after": ""})
    now = [{**n, "code": code(n["group"]), "number": number(items[n["flow"]]["flow"]["card"]) if n["flow"] else ""}
           for n in now]
    second = _key(folder, SECOND)
    second = group(second, folder) if isinstance(second, str) else ""
    opened = bool(second) and ruled_group(items, every.get(second, []))
    line_of = {}
    for k, n in enumerate(now, 1):
        line_of.setdefault(n["group"], k)
    free = [k for k in range(len(now) + 1, AT_ONCE + 1) if k == 1 or opened]
    turns, aside, ready = [], [], []
    for g in out:
        under = every[g["name"]]
        if g["mark"] in ("done", "building"):
            g["stands"] = g["mark"]
        elif g["mark"] == "ruled":
            (aside if g["held"] else turns).append(g["code"])
            g["stands"], g["turn"] = ("aside", 0) if g["held"] else ("turn", len(turns))
        elif g["name"] in line_of:
            g["stands"], g["line"] = "line", line_of[g["name"]]
        elif waits := (_unruled(folder, items, under) if under else [""]):
            g["stands"], g["after"] = "later", code(waits[-1])
        else:
            ready.append(g)
    for k, g in enumerate(ready):
        g["stands"] = "start" if k < len(free) else "next" if k == len(free) else "ready"
        g["line"] = free[k] if k < len(free) else 0
    lines = [{"line": k, "holds": now[k - 1]["code"] if k <= len(now) else "",
              "number": now[k - 1]["number"] if k <= len(now) else "",
              "start": next((g["code"] for g in ready if g["stands"] == "start" and g["line"] == k), ""),
              "closed": k > len(now) and k not in free} for k in range(1, AT_ONCE + 1)]
    starts = [{"group": g["code"], "line": g["line"]} for g in ready if g["stands"] == "start"]
    if not build and turns:
        starts.append({"build": turns[0]})
    building = {**build, "code": code(build["group"]),
                "number": number(items[build["flow"]]["flow"]["card"]) if build["flow"] else ""} if build else {}
    return {"groups": out, "now": now, "building": building, "next": nxt, "lines": lines, "second": code(second),
            "turns": turns, "aside": aside, "starts": starts, "asks": [h for g in out for h in g["held"]],
            "then": next((g["code"] for g in ready if g["stands"] == "next"), "")}


def _doc(folder: str) -> dict:
    """topics.json, whole, or Refused when it cannot be read."""
    try:
        with open(os.path.join(folder, TOPICS_FILE), encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise Refused(f"{TOPICS_FILE} names no group yet.")
    except (OSError, ValueError) as e:
        raise Refused(f"{TOPICS_FILE} cannot be read: {e}.")


def mark_label(items: dict, now: dict) -> str:
    """What the mark names, as a sentence names it: a group, or a flow by
    its number and title."""
    if not now.get("flow"):
        return now["group"]
    n = number(items[now["flow"]]["flow"]["card"])
    return (f"flow {n}, " if n else "") + items[now["flow"]]["title"]


def _target(folder: str, items: dict, word: str) -> tuple:
    """The group a word names and its flows, or one flow's file and itself
    alone, as (group, flow, flows), or Refused naming the groups."""
    g, one = group(word, folder), ""
    if not g:
        try:
            one = find(items, word)
        except Refused:
            one = ""
        if one and not items[one]["state"]:
            one = ""
    if not g and not one:
        every = ", ".join(n for n, _ in groups(folder)[0]) or "none yet"
        raise Refused(f"{word!r} is none of the groups, nor a flow: {every}.")
    if g:
        under = flows_of(items, g, folder)
        if not under:
            raise Refused(f"{g} holds no flow.")
        if all(items[i]["state"] == "built" for i in under):
            raise Refused(f"{g} is done: each of its flows reads built.")
        return g, "", under
    if items[one]["state"] == "built":
        raise Refused(f"{items[one]['title']} reads built.")
    if not placed(items[one], folder):
        raise Refused(f"{items[one]['title']} sits under no group.")
    return "", one, [one]


def _unruled(folder: str, items: dict, under: list) -> list:
    """The groups flows `under` rest on that are not yet ruled."""
    every = by_group(folder, items)
    return [n for n in needs(folder, items, under) if not ruled_group(items, every[n])]


def mark_now(folder: str, word: str) -> list:
    """The group a thinker starts, or the one flow, marked now on the
    agenda, beside any mark standing. Refused for a group holding no flow,
    done, ruled or already marked; for a flow built or ruled; while
    AT_ONCE marks stand, naming them; for a second mark while the group
    topics.json names as "second" is not ruled; while a group it rests on
    is not ruled, naming it; and for a group while an earlier group of the
    order is free, naming it. Free: not ruled, not marked now, and each
    group it rests on ruled. A mark whose flows all read ruled stands no
    more, and is dropped here."""
    with locked(folder):
        items, _ = read(folder)
        g, one, under = _target(folder, items, word)
        label = g or mark_label(items, {"group": "", "flow": one})
        now = now_of(folder, items)
        if any((n["group"] == g and not n["flow"]) if g else n["flow"] == one for n in now):
            raise Refused(f"{label} is already marked now.")
        if all(items[i]["state"] in ("ruled", "built") for i in under):
            raise Refused(f"{label} is ruled: its thinking is done. `agenda.py build` marks its build's start.")
        if len(now) >= AT_ONCE:
            raise Refused(f"{AT_ONCE} groups are thought at once, at most: "
                          + " and ".join(mark_label(items, n) for n in now) + " are marked now.")
        if now:
            second = group(_key(folder, SECOND) or "", folder) if isinstance(_key(folder, SECOND), str) else ""
            if not second:
                raise Refused(f"One group is thought at a time: {mark_label(items, now[0])} is marked now.")
            if not ruled_group(items, flows_of(items, second, folder)):
                raise Refused(f"A second group is thought once {second} is ruled. "
                              f"{mark_label(items, now[0])} is marked now.")
        if waits := _unruled(folder, items, under):
            raise Refused(f"{label} rests on {', '.join(waits)}, not yet ruled.")
        if g:
            every, taken = by_group(folder, items), {n["group"] for n in now if not n["flow"]}
            for name, _ in groups(folder)[0]:
                if name == g:
                    break
                if (name not in taken and every[name] and not ruled_group(items, every[name])
                        and not _unruled(folder, items, every[name])):
                    raise Refused(f"{name} comes first in the order, and is free: take {name}.")
        d = _doc(folder)
        d[NOW] = [{"group": n["group"]} if not n["flow"] else {"flow": n["flow"]} for n in now] + [
            {"group": g} if g else {"flow": one}]
        registry.write_whole(os.path.join(folder, TOPICS_FILE), dumped(d))
        return [f"{label} is marked now."]


def lift_now(folder: str, word: str) -> list:
    """The now mark of a group, or of its one flow, lifted before its last
    flow is ruled: a mark set while no thinker holds it. Refused for one
    not marked now."""
    with locked(folder):
        items, _ = read(folder)
        g, one, _ = _target(folder, items, word)
        label = g or mark_label(items, {"group": "", "flow": one})
        now = now_of(folder, items)
        kept = [n for n in now if not ((n["group"] == g and not n["flow"]) if g else n["flow"] == one)]
        if len(kept) == len(now):
            raise Refused(f"{label} is not marked now.")
        d = _doc(folder)
        d[NOW] = [{"group": n["group"]} if not n["flow"] else {"flow": n["flow"]} for n in kept]
        registry.write_whole(os.path.join(folder, TOPICS_FILE), dumped(d))
        return [f"{label}'s now mark is lifted."]


def mark_building(folder: str, word: str) -> list:
    """The group whose build starts, or the one flow, marked building, by
    the session starting its drive. Refused unless each of its flows reads
    ruled or built; while another group reads Building, naming it; while
    it is held, naming each question, as it steps aside and the next group
    in turn takes its turn; and for a group while an earlier group waits in
    turn, naming it. Marked again, it says so, and writes nothing."""
    with locked(folder):
        items, _ = read(folder)
        g, one, under = _target(folder, items, word)
        label = g or mark_label(items, {"group": "", "flow": one})
        if build := building_of(folder, items):
            if (build["group"] == g and not build["flow"]) if g else build["flow"] == one:
                return [f"{label} already reads Building."]
            raise Refused(f"{mark_label(items, build)} reads Building. One group builds at a time.")
        if waits := [items[i]["title"] for i in under if items[i]["state"] == "open"]:
            raise Refused(f"{label} is not ruled: {'; '.join(waits)} still read{'s' if len(waits) == 1 else ''} open.")
        every = by_group(folder, items)
        held, _ = _holds(items, every)
        turn = [name for name, _ in groups(folder)[0] if _in_turn(items, every[name], held[name])]
        if mine := [h for h in held[g or placed(items[one], folder)[0]] if not one or h["flow"] == one]:
            asked = "; ".join(f"question {h['question']} on {mark_label(items, {'group': '', 'flow': h['flow']})}, "
                              f"raised reviewing {mark_label(items, {'group': '', 'flow': h['by']})}" for h in mine)
            nxt = next((name for name in turn if name != g), "")
            raise Refused(f"{label} is held: {asked}, still block{'s' if len(mine) == 1 else ''} it. It steps aside"
                          + (f", and {nxt} takes its turn." if nxt else "."))
        if g and turn and turn[0] != g:
            raise Refused(f"{turn[0]} comes first in turn: build {turn[0]}.")
        d = _doc(folder)
        d[BUILDING] = {"group": g} if g else {"flow": one}
        registry.write_whole(os.path.join(folder, TOPICS_FILE), dumped(d))
        return [f"{label} reads Building."]


def _drop(folder: str, key: str) -> None:
    """One key taken out of topics.json. Called inside the folder's lock."""
    d = _doc(folder)
    d.pop(key, None)
    registry.write_whole(os.path.join(folder, TOPICS_FILE), dumped(d))


def _lift_now(folder: str, items: dict) -> list:
    """Each now mark whose flows all read ruled, lifted. Called inside the
    folder's lock, once a flow reads ruled."""
    every = marks(folder)
    kept = [m for m in every if _standing(folder, items, m, ("ruled", "built"))]
    if len(kept) == len(every):
        return []
    d = _doc(folder)
    d[NOW] = kept
    registry.write_whole(os.path.join(folder, TOPICS_FILE), dumped(d))
    return [f"The now mark lifts from {m['group'] if 'group' in m else items.get(m['flow'], {}).get('title', m['flow'])}: "
            "its flows read ruled." for m in every if m not in kept]


def _lift(folder: str, items: dict, i: str) -> list:
    """The build mark lifted, when flow `i` was its group's last built, or
    the marked flow's own. Called inside the folder's lock."""
    m = marked(folder)
    if not m:
        return []
    if m.get("flow") == i:
        said = f"The build mark lifts from {mark_label(items, {'group': '', 'flow': i})}."
    elif (name := group(m.get("group", ""), folder)) and name in placed(items[i], folder) and all(
            items[f]["state"] == "built" for f in flows_of(items, name, folder)):
        said = f"The build mark lifts from {name}: its last flow reads built."
    else:
        return []
    _drop(folder, BUILDING)
    return [said]


def order_groups(folder: str, words) -> list:
    """topics.json's groups, set in the order named, each by its code or
    its name. Refused unless every group is named, once each."""
    words = [w.strip() for w in words if w.strip()]
    with locked(folder):
        found, unread = groups(folder)
        if unread:
            raise Refused(unread)
        names, faults = [], []
        for w in words:
            g = group(w, folder)
            if not g:
                faults.append(f"{w!r} is none of the groups")
            elif g in names:
                faults.append(f"{code(g)} is named twice")
            else:
                names.append(g)
        faults += [f"{code(n)} is not named" for n, _ in found if n not in names and not faults]
        if faults or not names:
            raise Refused("An order names every group once: " + ("; ".join(faults) or "none is named") + ".")
        d = _doc(folder)
        by = {" ".join(g["name"].split()): g for g in d["groups"]}
        d["groups"] = [by[n] for n in names]
        registry.write_whole(os.path.join(folder, TOPICS_FILE), dumped(d))
        return [f"The {len(names)} groups read in this order: " + ", ".join(code(n) for n in names) + "."]


def retitle_group(folder: str, word: str, name: str) -> list:
    """A group's name, replaced in topics.json, its place kept; each flow
    under it, its now mark, its build mark and the "second" code follow.
    Refused for a word naming no group, and a name another group or a
    topic holds, by its whole name or its code. On 27 November 2026 a
    redraw renamed M3 to M11, and no verb held their flows."""
    name = " ".join((name or "").split())
    with locked(folder):
        found, unread = groups(folder)
        if unread:
            raise Refused(unread)
        old = group(word, folder)
        if not old:
            raise Refused(f"{word!r} is none of the groups: " + ", ".join(n for n, _ in found) + ".")
        if not slug(name):
            raise Refused("A group needs a name with a letter or a digit in it.")
        if name == old:
            raise Refused(f"{old} already reads so.")
        if clash := next((n for n, _ in found if n != old and slug(code(n)) == slug(code(name))), ""):
            raise Refused(f"{name!r} would share {code(clash)} with {clash}.")
        if topic(name):
            raise Refused(f"{name!r} is already a topic.")
        items, _ = read(folder)
        under = [i for i, it in items.items() if it["state"] and placed(it, folder) == [old]]
        d = _doc(folder)
        for g in d["groups"]:
            if " ".join(g["name"].split()) == old:
                g["name"] = name
        if isinstance(d.get(NOW), list):
            d[NOW] = [{"group": name} if _one(m).get("group") == old else m for m in d[NOW]]
        if _one(d.get(BUILDING)).get("group") == old:
            d[BUILDING] = {"group": name}
        if d.get(SECOND) == code(old):
            d[SECOND] = code(name)
        registry.write_whole(os.path.join(folder, TOPICS_FILE), dumped(d))
        for i in under:
            items[i]["topics"] = [name]
            _write(folder, i, items[i])
        return [f"{old} now reads {name}, with its {len(under)} flow{'' if len(under) == 1 else 's'}."]


def apart(one: dict, two: dict) -> bool:
    """Whether two items sit in two phases, each naming its own."""
    return bool(one["phase"] and two["phase"] and one["phase"] != two["phase"])


# ---- reading a rule's source -------------------------------------------------------------

def wave_item(folder: str, k: int) -> str:
    """Wave item `k` in a session's waves folder, whole, or "" when no wave
    there holds it."""
    try:
        names = sorted(os.listdir(folder))
    except OSError:
        return ""
    for name in names:
        if not waves.WAVE.fullmatch(name):
            continue
        with open(os.path.join(folder, name), encoding="utf-8") as f:
            _, found = waves.parse(f.read())
        for it in found:
            if it["n"] == str(k):
                return "\n".join(v for v in it.values() if v and v != it["n"])
    return ""


def spoken(nn: str, k: int) -> str:
    """Turn `k` of session NN's transcript, whole, or "" when it holds none."""
    import transcripts
    path, _ = transcripts.find(nn)
    said = transcripts.turns(path, nn) if path else []
    return "\n".join(said[k - 1][2]) if 0 < k <= len(said) else ""


def said(source: str, sessions: str = registry.WORK) -> list:
    """The texts a source names: session NN's wave item K and its turn K,
    each when it exists. Refused when its form is wrong, or neither can be
    read."""
    m = SOURCE.fullmatch(source.strip())
    if not m:
        raise Refused(f"A source reads as a session, then its turn or its wave's item, as 01:64 or 10:13: "
                      f"never {source!r}.")
    nn, k = m.group(1), int(m.group(2))
    texts = [t for t in (wave_item(os.path.join(sessions, nn, registry.WAVES), k), spoken(nn, k)) if t]
    if not texts:
        raise Refused(f"Its source, {source}, cannot be read: session {nn} holds no turn {k}, and no wave item {k}.")
    return texts


def split(text: str) -> list:
    """A text's sentences, each without its list marker or outer spaces."""
    out = []
    for line in text.splitlines():
        line = sentences.MARKER.sub("", line).strip()
        out += [s.strip() for s in sentences.SPLIT.split(line) if s.strip()]
    return out


# ---- the drawing's rules ----------------------------------------------------------------

def loops(items: dict) -> set:
    """Each link a hand-made loop holds, as "parent>child", met as the
    page meets it: items walked in file-name order, links in file order.
    The page leaves these links out, and so does columns()."""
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
    """The items a link from `parent` to `child` would close a loop through,
    from `child` back to itself, or [] when it closes none."""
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
    """What a hand edit broke: a topics.json that cannot be read, or its
    groups, a now mark naming no group nor flow, an unreadable file, a file with no pointer line, a note opening
    with What that breaks its shape, a link to no item, a loop, an item
    under no topic or under one outside TOPICS, an item in no phase or one
    outside PHASES, a wait joining two phases, a colour, which no item
    wears, and a card on a plain item but a phase's Verify item. A flow
    is held to its own: a state of open, ruled or built, its group, the
    first phase, sections it keeps, and a Questions line its questions agree
    with."""
    items, broken = read(folder)
    named, unread = groups(folder)
    out = ([UNREAD] if UNREAD else []) + ([unread] if unread else []) + [f"{name} cannot be read." for name in broken]
    for word, m in [("now", m) for m in marks(folder)] + [("building", marked(folder))]:
        if m and not (group(m["group"], folder) if "group" in m else (items.get(m["flow"]) or {}).get("state")):
            out.append(f"{TOPICS_FILE} marks {word} {next(iter(m.values()))}, which is no group nor flow.")
    for i, it in sorted(items.items()):
        if not it["pointed"]:
            out.append(f"{i}.md does not open with the pointer line.")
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
        if it["state"]:
            out += flow_problems(folder, i, it)
        else:
            out += [f"{i}.md names {t}, which is none of the topics." for t in it["topics"] if not topic(t)]
        if it["colour"]:
            out.append(f"{i}.md wears a colour, but an item wears none of its own.")
        if it["card"] and not verifies_phase(it):
            out.append(f"{i}.md keeps a card, and only a flow or a phase's Verify item keeps one.")
    for link in sorted(loops(items)):
        p, _, c = link.partition(">")
        out.append(f"{c}.md and {p}.md close a loop.")
    out += [f"{o}.md never waits on {i}.md: would phase {items[i]['phase']} open without it?"
            for i, o in unreached(items)]
    return out


def flow_problems(folder: str, i: str, it: dict) -> list:
    """What a hand edit broke on one flow."""
    out = [f"{i}.md names {t}, which is none of the groups." for t in it["topics"] if not group(t, folder)]
    if it["state"] not in STATES:
        out.append(f"{i}.md reads state {it['state']}, which is none of {listed(STATES)}.")
    if FIRST and it["phase"] != FIRST:
        out.append(f"{i}.md is a flow in phase {it['phase'] or 'none'}: a flow sits in phase {FIRST}, always.")
    out += [f"{i}.md holds a section no flow keeps: {head!r}." for head in it["flow"]["unread"]]
    for q in it["flow"]["questions"]:
        if q["ended"] != bool(q["ending"]):
            out.append(f"{i}.md's question {q['n']} reads {question_state(q)}, but "
                       + ("holds no \"Ended:\" line." if q["ended"] else "holds an \"Ended:\" line."))
    if it["asked"] != (want := asked_line(it["flow"])):
        out.append(f"{i}.md's Questions line reads {it['asked'] or 'nothing'}, but its open questions read {want}.")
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


def flow_text(flow: dict) -> str:
    """A flow's sections, as its file writes them under its note."""
    out = []
    for q in flow["questions"]:
        tail = "".join(f"\n{name}: {q[key]['source']} · {q[key]['text']}"
                       for name, key in (("Until", "until"), ("Ended", "ending")) if q.get(key))
        out.append(f"## Question {q['n']} · {'blocks' if q['blocks'] else 'waits'} · {question_state(q)} · "
                   f"{q['date']} · from {q['by']}\n\n{q['text']}{tail}")
    for r in flow["rules"]:
        tail = ("".join(f"\nUnagreed: {u['source']} · {u['reason']}" for u in r.get("unagreed", []))
                + "".join(f"\n{n}: {r[n.lower()]}" for n in ("Test", "Passing") if r[n.lower()]))
        out.append(f"## Rule {r['n']} · {r['status']} · question {r['question']} · {r['source']}\n\n{r['text']}{tail}")
    for la in flow["later"]:
        out.append(f"## Later · {la['date']} · {la['item']}\n\n{la['text']}")
    for s in flow["stops"]:
        out.append(f"## Stop · {s['date']}\n\n" + "\n".join(f"{n}: {s[n.lower()]}" for n in STOP_LINES))
    for o in flow["reopened"]:
        out.append(f"## Reopened · {o['date']} · by {o['by']}\n\n{o['reason']}")
    if flow["places"]:
        out.append(f"{PLACES}\n\n" + "\n".join(place_text(p) for p in flow["places"]))
    if flow["card"].strip():
        out.append(f"{CARD}\n\n{flow['card'].strip()}")
    return "\n\n".join(out)


def text_of(it: dict) -> str:
    head = [POINTER, "", f"# {it['title']}", "", f"Waits on: {', '.join(it['after']) or 'nothing'}",
            f"Topics: {', '.join(it['topics'])}"] + ([f"Phase: {it['phase']}"] if it["phase"] else [])
    flow = it.get("flow")
    if it.get("state"):
        head += [f"State: {it['state']}", f"Questions: {asked_line(flow)}"]
    tail = ([it["note"].strip()] + ([flow_text(flow)] if flow and flow_text(flow) else [])
            + ([f"{CARD}\n\n{it['card'].strip()}"] if not flow and it.get("card", "").strip() else []))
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


def _shaped(note: str, flow: bool = False) -> str:
    """The note, each line trimmed, or Refused when it breaks its shape or
    its What opens with no action and size. A flow's opens with Build; a
    plain item's never does."""
    if why := shape(note):
        raise Refused(f"The note breaks the README's item shape: {why}.")
    did = action(note)
    if flow and did != BUILD:
        raise Refused("A flow's What opens with Build and its size, as \"What: Build, large: …\".")
    if not did or (did == BUILD and not flow):
        raise Refused(("Build is a flow's action alone. " if did == BUILD else "")
                      + "The note's What opens with no action and size, as \"What: Fix, small: …\". "
                      "The action is Look at, Verify, Fix, Do or Decide; the size small, medium or large."
                      + (f" A screen may follow the size: {listed(SCREENS)}." if SCREENS else ""))
    return "\n".join(row.strip() for row in note.strip().splitlines())


def topics_of(words) -> list:
    """The topics named, in TOPICS' order, or Refused: none named, or one
    outside them. A word may hold several, between commas."""
    named = [w.strip() for word in words for w in word.split(",") if w.strip()]
    if not named:
        raise Refused(f"An item sits under one topic at least. The topics: {', '.join(NAMES)}.")
    for word in named:
        if not topic(word):
            raise Refused(f"{word!r} is none of the topics: {', '.join(NAMES)}.")
    return placed({"topics": named})


def groups_of(folder: str, words) -> list:
    """The one group named, as a list, or Refused: none named, one outside
    the groups, or two. A word naming a group is read whole, so a group's
    name may hold a comma; any other word may hold several, between commas."""
    named = [w.strip() for word in words
             for w in ([word] if group(word.strip(), folder) else word.split(",")) if w.strip()]
    every = ", ".join(name for name, _ in groups(folder)[0]) or "none yet"
    if not named:
        raise Refused(f"A flow sits under its group. The groups: {every}.")
    for word in named:
        if not group(word, folder):
            raise Refused(f"{word!r} is none of the groups: {every}.")
    found = placed({"topics": named, "state": "open"}, folder)
    if len(found) > 1:
        raise Refused(f"A flow sits under one group. The groups: {every}.")
    return found


def phase_of(word: str) -> str:
    """The phase a word names, or Refused: none named while the project
    names phases, or one outside them. With no phases, ""."""
    word = (word or "").strip()
    if not PHASES:
        if word:
            raise Refused("This agenda has no phases.")
        return ""
    if word not in PHASES:
        raise Refused(f"An item sits in one phase: {listed(PHASES)}.")
    return word


def _flow_phase(word: str) -> str:
    """A flow's phase: the first, named or not, or Refused."""
    if (word or "").strip() not in ("", FIRST):
        raise Refused(f"A flow sits in phase {FIRST}, always.")
    return FIRST


def _across(child: dict, parent: dict) -> None:
    """Refused when the wait would join two phases."""
    if apart(child, parent):
        raise Refused(f"{child['title']}, in phase {child['phase']}, cannot wait on {parent['title']}, in phase "
                      f"{parent['phase']}. A phase's items wait only on its own.")


def _waits(items: dict, ps: list) -> str:
    return "waiting on " + ", ".join(items[p]["title"] for p in ps) + "." if ps else "waiting on nothing."


def add(folder: str, name: str, topics, after: list = (), note: str = "", phase: str = "",
        before: list = ()) -> list:
    """A new item under `topics`, in `phase`, waiting on `after`, each of
    `before` waiting on it, its note holding its What at least. A note
    whose What opens with Build makes a flow: under its group, in the first
    phase, open, with no question. A plain item is held to the README's
    "What enters it": refused when sized small, and when its phase's Open
    item would never wait on it. On 26 November 2026 four leftovers sat in
    Phase 1, waiting on nothing and waited on by nothing."""
    with locked(folder):
        items, _ = read(folder)
        i = _free(items, name)
        flow = action(note) == BUILD
        tops = groups_of(folder, topics) if flow else topics_of(topics)
        note = _shaped(note, flow)
        if not flow and size(note) == "small":
            raise Refused("A small item never enters my agenda: one session, under an hour. A session does it at "
                          "once. Otherwise `note` folds it into the milestone it serves. Serving none, it is dropped.")
        it = {"title": name.strip(), "after": [], "topics": tops, "colour": "", "note": note, "pointed": True,
              "phase": _flow_phase(phase) if flow else phase_of(phase), "state": "open" if flow else "",
              "flow": sections([]) if flow else None}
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
        return [f"Added {it['title']} as {i}.md, " + ("a flow, open, " if flow else "") + f"under {', '.join(tops)}"
                + (f", in phase {it['phase']}" if it["phase"] else "") + f", {_waits(items, it['after'])}"
                + (" Now waiting on it: " + ", ".join(items[c]["title"] for c in waiters) + "." if waiters else "")]


def set_topics(folder: str, item: str, topics) -> list:
    """`item`'s topics, replaced by `topics`: a flow's, by its group."""
    with locked(folder):
        items, _ = read(folder)
        i = find(items, item)
        tops = groups_of(folder, topics) if items[i]["state"] else topics_of(topics)
        if tops == items[i]["topics"]:
            raise Refused(f"{items[i]['title']} already sits under {', '.join(tops)}.")
        items[i]["topics"] = tops
        _write(folder, i, items[i])
        return [f"{items[i]['title']} now sits under {', '.join(tops)}."]


def link(folder: str, item: str, parent: str) -> list:
    """`item` now waits on `parent` too. An item waiting on nothing no longer
    comes out of its rectangles."""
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
    """`item` no longer waits on `parent`. Waiting on nothing, it comes out
    of its topics' rectangles."""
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
    """`item` takes a new name, and its file the name's. Every item waiting
    on it, and every flow naming it, is rewritten first, the old file
    deleted last."""
    with locked(folder):
        items, _ = read(folder)
        old = find(items, item)
        new = _free(items, name, but=old)
        was = items[old]["title"]
        items[old]["title"] = name.strip()
        _write(folder, new, items[old])
        if new != old:
            for i, it in items.items():
                refs = [x for part, field in REFS for x in (it["flow"] or {}).get(part, []) if x[field] == old]
                if old in it["after"] or refs:
                    it["after"] = [new if p == old else p for p in it["after"]]
                    for part, field in REFS if it["flow"] else ():
                        for x in it["flow"][part]:
                            x[field] = new if x[field] == old else x[field]
                    _write(folder, new if i == old else i, it)
            os.remove(os.path.join(folder, f"{old}.md"))
        return [f"{was} is now {name.strip()}, in {new}.md."]


def set_phase(folder: str, item: str, phase: str) -> list:
    """`item` moves to `phase`. Refused while it waits on, or is waited on
    by, an item in another phase, and for a flow, which never moves."""
    with locked(folder):
        items, _ = read(folder)
        i = find(items, item)
        to = _flow_phase(phase) if items[i]["state"] else phase_of(phase)
        if to == items[i]["phase"]:
            raise Refused(f"{items[i]['title']} already sits in phase {to}.")
        moving = {**items[i], "phase": to}
        for p in items[i]["after"]:
            if p in items:
                _across(moving, items[p])
        for c in waiting(items, i):
            _across(items[c], moving)
        items[i] = moving
        _write(folder, i, moving)
        return [f"{moving['title']} now sits in phase {to}."]


def set_note(folder: str, item: str, note: str) -> list:
    """`item`'s note, replaced whole. Refused when it breaks its shape. A
    flow keeps its sections and its card."""
    with locked(folder):
        items, _ = read(folder)
        i = find(items, item)
        items[i]["note"] = _shaped(note, bool(items[i]["state"]))
        _write(folder, i, items[i])
        return [f"{items[i]['title']}'s note is written."]


def down(folder: str, item: str) -> list:
    """`item`, dealt with, comes down with its lines. What waited on it now
    waits on what it waited on, so no wait is lost; one left waiting on
    nothing comes out of its topics' rectangles. What waited on it is
    rewritten first, its file deleted last. A flow never comes down."""
    with locked(folder):
        items, _ = read(folder)
        i = find(items, item)
        if items[i]["state"]:
            raise Refused(f"{items[i]['title']} is a flow, and a flow never comes down. "
                          "Built, it stays, shown as built, so it can reopen.")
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


# ---- writing a flow ---------------------------------------------------------------------

def today() -> str:
    return datetime.date.today().isoformat()


def _flow(items: dict, name: str) -> str:
    """A flow by its file name or its name, or Refused: no item, no flow,
    or a section no flow keeps, which a write would lose."""
    i = find(items, name)
    it = items[i]
    if not it["state"]:
        raise Refused(f"{it['title']} is no flow: only a flow takes this verb.")
    if it["flow"]["unread"]:
        raise Refused(f"{it['title']} holds a section no flow keeps, {it['flow']['unread'][0]!r}: "
                      "a write would lose it.")
    return i


def _open_to_change(it: dict) -> None:
    """Refused when the flow is built: its rules hold until it reopens."""
    if it["state"] == "built":
        raise Refused(f"{it['title']} reads built: reopen it first, with its reason.")


def _text(text: str, what: str) -> str:
    """Stdin's text, trimmed, or Refused: empty, or holding a line a flow's
    file keeps for its sections."""
    text = "\n".join(line.rstrip() for line in (text or "").strip().splitlines())
    if not text:
        raise Refused(f"{what} comes on stdin, and it is empty.")
    if any(line.startswith("## ") for line in text.splitlines()):
        raise Refused(f"{what} holds no line opening with \"## \": a flow's file keeps those for its sections.")
    return text


def ask(folder: str, flow: str, by: str, text: str, blocks: bool = False) -> list:
    """A question joins the flow it is about, with its date and the flow
    under review. Blocking, the flow cannot be ruled while it is open."""
    with locked(folder):
        items, _ = read(folder)
        i = _flow(items, flow)
        if not by.strip():
            raise Refused("A question names the flow under review, as --from FLOW.")
        b = find(items, by)
        if not items[b]["state"]:
            raise Refused(f"{items[b]['title']} is no flow: a question is raised reviewing a flow.")
        text = _question_text(text, "A question")
        it = items[i]
        n = 1 + max([0] + [q["n"] for q in it["flow"]["questions"]])
        it["flow"]["questions"].append({"n": n, "blocks": blocks, "open": True, "date": today(), "by": b,
                                        "text": text, "ended": False, "ending": None, "until": None})
        _write(folder, i, it)
        return [f"Question {n} joins {it['title']}, " + ("blocking it" if blocks else "waiting on it")
                + f", raised reviewing {items[b]['title']}."]


def _question_text(text: str, what: str) -> str:
    """A question's text, trimmed, or Refused as _text refuses, or holding
    a line its section keeps apart."""
    text = _text(text, what)
    if any(ENDED.fullmatch(line) or UNTIL.fullmatch(line) for line in text.splitlines()):
        raise Refused("A question's \"Ended:\" and \"Until:\" lines come with end and until, never with its text.")
    return text


def _source(source: str, what: str) -> str:
    """A source, trimmed, or Refused: none, or not as 01:64."""
    source = (source or "").strip()
    if not source:
        raise Refused(f"{what} names its source, as --source 01:64: a session's turn, or a wave's item.")
    if not SOURCE.fullmatch(source):
        raise Refused(f"A source reads as a session, then its turn or its wave's item, as 01:64 or 10:13: "
                      f"never {source!r}.")
    return source


def _question(it: dict, question: str) -> dict:
    """A flow's question by its number, or Refused."""
    q = next((q for q in it["flow"]["questions"] if str(q["n"]) == str(question).strip()), None)
    if not q:
        raise Refused(f"{it['title']} holds no question {question}.")
    return q


def _still_open(it: dict, q: dict) -> None:
    """Refused when the question is answered or ended."""
    if not q["open"]:
        raise Refused(f"Question {q['n']} on {it['title']} is already {question_state(q)}.")


def rephrase(folder: str, flow: str, question: str, source: str, text: str) -> list:
    """A question's text, replaced, its source kept as the text's last
    line, "Reworded, from 01:64.", where its file, show and 1100 read it.
    Its number, state, date and the flow that raised it are kept. It works
    on a built flow too, and changes no rule. Refused, as reword is, with
    no source or a misread one."""
    source = _source(source, "A rephrase")
    with locked(folder):
        items, _ = read(folder)
        i = _flow(items, flow)
        it = items[i]
        q = _question(it, question)
        q["text"] = f"{_question_text(text, 'A rephrased question')}\n\nReworded, from {source}."
        _write(folder, i, it)
        return [f"Question {q['n']} on {it['title']} is reworded, from {source}."]


def end(folder: str, flow: str, question: str, source: str, ending: str) -> list:
    """An open question ends with its ending, on one line, from its source,
    kept under it as "Ended: 02:71 · its ending". It works on a flow that
    reads open, ruled or built, and changes no rule, place, card or state.
    Refused for a question the flow lacks, one already answered or ended,
    an empty ending, and no source."""
    source = _source(source, "An ending")
    with locked(folder):
        items, _ = read(folder)
        i = _flow(items, flow)
        it = items[i]
        q = _question(it, question)
        _still_open(it, q)
        q.update(open=False, ended=True,
                 ending={"source": source, "text": " ".join(_text(ending, "An ending").split())})
        _write(folder, i, it)
        return [f"Question {q['n']} on {it['title']} is ended, from {source}. {it['title']} still reads {it['state']}."]


def until(folder: str, flow: str, question: str, source: str, step: str) -> list:
    """The step an open question waits on, one line, from its source, kept
    under it as "Until: 02:71 · its step", replacing any before. It works
    on a flow that reads open, ruled or built, and changes no rule, place,
    card or state. Refused as end is, and for a step on more than one line."""
    source = _source(source, "A step")
    rows = [r.strip() for r in (step or "").strip().splitlines() if r.strip()]
    if len(rows) > 1:
        raise Refused("The step a question waits on comes on stdin, as one line.")
    with locked(folder):
        items, _ = read(folder)
        i = _flow(items, flow)
        it = items[i]
        q = _question(it, question)
        _still_open(it, q)
        q["until"] = {"source": source, "text": _text("\n".join(rows), "A step")}
        _write(folder, i, it)
        return [f"Question {q['n']} on {it['title']} waits until \"{q['until']['text']}\", from {source}."]


def answer(folder: str, flow: str, question: str, source: str, rule: str, sessions: str = registry.WORK) -> list:
    """A rule answers an open question, from its source. It reads proposed.
    Refused with no source, when the rule says I, my or me outside double
    quotes, or when a sentence of it is, word for word, a sentence of its
    source."""
    if not (source or "").strip():
        raise Refused("An answer names its source, as --source 01:64: a session's turn, or a wave's item.")
    with locked(folder):
        items, _ = read(folder)
        i = _flow(items, flow)
        it = items[i]
        _open_to_change(it)
        q = _question(it, question)
        _still_open(it, q)
        rule = _rule_text(rule, "An answer's rule")
        source = source.strip()
        theirs = {s.casefold() for text in said(source, sessions) for s in split(text)}
        for s in split(rule):
            if s.casefold() in theirs:
                raise Refused(f"The rule repeats its source word for word: {s!r} is a sentence of {source}. "
                              "Write the rule from those words, never the words themselves.")
        n = 1 + max([0] + [r["n"] for r in it["flow"]["rules"]])
        q["open"] = False
        it["flow"]["rules"].append({"n": n, "status": "proposed", "question": q["n"], "source": source,
                                    "text": rule, "test": "", "passing": "", "unagreed": []})
        _write(folder, i, it)
        return [f"Rule {n} on {it['title']} answers question {q['n']}, from {source}. It reads proposed."]


def _rule_text(rule: str, what: str) -> str:
    """A rule's text, trimmed, or Refused: empty, holding a line its
    section keeps apart, or saying I, my or me outside double quotes."""
    rule = _text(rule, what)
    if any(line.startswith(("Test:", "Passing:")) for line in rule.splitlines()):
        raise Refused("A rule's test and passing line come with built, never with its answer.")
    if any(line.startswith("Unagreed:") for line in rule.splitlines()):
        raise Refused("A rule's \"Unagreed:\" line comes with unagree, never with its text.")
    if m := FIRST_PERSON.search(sentences.QUOTE.sub(" ", rule)):
        raise Refused(f"The rule says {m.group(0)!r}. A flow's rule says how the thing works, "
                      "never \"I\", \"my\" or \"me\".")
    return rule


def _rule(it: dict, rule: str) -> dict:
    """A flow's rule by its number, or Refused."""
    r = next((r for r in it["flow"]["rules"] if str(r["n"]) == str(rule).strip()), None)
    if not r:
        raise Refused(f"{it['title']} holds no rule {rule}.")
    return r


def reword(folder: str, flow: str, rule: str, source: str, text: str) -> list:
    """A proposed rule's text and source, replaced; its number and its
    question kept. It still reads proposed, until my yes. Refused for a
    ruled rule, a built flow, and as answer refuses a rule's text. It never
    checks the text against its source's own sentences: my one exception
    to standing rule 27's enforcer, for reword alone."""
    source = (source or "").strip()
    if not source:
        raise Refused("A reword names its source, as --source 01:64: a session's turn, or a wave's item.")
    if not SOURCE.fullmatch(source):
        raise Refused(f"A source reads as a session, then its turn or its wave's item, as 01:64 or 10:13: "
                      f"never {source!r}.")
    with locked(folder):
        items, _ = read(folder)
        i = _flow(items, flow)
        it = items[i]
        _open_to_change(it)
        r = _rule(it, rule)
        if r["status"] != "proposed":
            raise Refused(f"Rule {r['n']} on {it['title']} reads {r['status']}: unagree it first, on my word.")
        r.update(text=_rule_text(text, "A reworded rule"), source=source)
        _write(folder, i, it)
        return [f"Rule {r['n']} on {it['title']} is reworded, from {source}. It reads proposed."]


def unagree(folder: str, flow: str, rule: str, source: str, reason: str, sessions: str = registry.WORK) -> list:
    """A ruled rule reads proposed again, so reword can take it. Run only
    on my word: its source names where I said it, its reason what I said,
    both kept on the rule. Refused for a proposed rule, a built flow, and
    a source that cannot be read."""
    if not (source or "").strip():
        raise Refused("An unagree names where it was said, as --source 01:64: a session's turn, or a wave's item.")
    source = source.strip()
    said(source, sessions)
    reason = " ".join(_text(reason, "An unagree's reason").split())
    with locked(folder):
        items, _ = read(folder)
        i = _flow(items, flow)
        it = items[i]
        _open_to_change(it)
        r = _rule(it, rule)
        if r["status"] != "ruled":
            raise Refused(f"Rule {r['n']} on {it['title']} already reads {r['status']}.")
        r["status"] = "proposed"
        r["unagreed"].append({"source": source, "reason": reason})
        _write(folder, i, it)
        return [f"Rule {r['n']} on {it['title']} reads proposed again, unagreed from {source}."]


def agree(folder: str, flow: str, rule: str) -> list:
    """A proposed rule reads ruled. Run only after my yes."""
    with locked(folder):
        items, _ = read(folder)
        i = _flow(items, flow)
        it = items[i]
        _open_to_change(it)
        r = _rule(it, rule)
        if r["status"] != "proposed":
            raise Refused(f"Rule {r['n']} on {it['title']} already reads {r['status']}.")
        r["status"] = "ruled"
        _write(folder, i, it)
        return [f"Rule {r['n']} on {it['title']} reads ruled."]


def _still(it: dict, verb: str) -> None:
    """Refused while a blocking question is open, or a rule reads proposed."""
    blocking = [str(q["n"]) for q in it["flow"]["questions"] if q["open"] and q["blocks"]]
    if blocking:
        raise Refused(f"{it['title']} cannot be {verb}: question" + ("s " if len(blocking) > 1 else " ")
                      + listed(blocking).replace(" or ", " and ") + (" block" if len(blocking) > 1 else " blocks")
                      + " it, still open.")
    proposed = [str(r["n"]) for r in it["flow"]["rules"] if r["status"] == "proposed"]
    if proposed:
        raise Refused(f"{it['title']} cannot be {verb}: rule" + ("s " if len(proposed) > 1 else " ")
                      + listed(proposed).replace(" or ", " and ") + (" still read" if len(proposed) > 1 else
                                                                      " still reads") + " proposed.")


def rule_flow(folder: str, flow: str) -> list:
    """The flow's state moves from open to ruled. Refused while a blocking
    question is open, or a rule reads proposed, each named."""
    with locked(folder):
        items, _ = read(folder)
        i = _flow(items, flow)
        it = items[i]
        if it["state"] != "open":
            raise Refused(f"{it['title']} already reads {it['state']}.")
        _still(it, "ruled")
        it["state"] = "ruled"
        _write(folder, i, it)
        return [f"{it['title']} reads ruled."] + _lift_now(folder, items)


def tested(text: str) -> dict:
    """Each rule's test and passing line, from stdin's blocks:

        Rule 1
        Test: code/x.test.ts, "the upload is read whole"
        Passing: ok 4 - the upload is read whole

    as {1: {"test", "passing"}}, or Refused when a line falls outside a
    block."""
    out, at = {}, None
    for line in (text or "").splitlines():
        line = line.strip()
        if not line:
            continue
        if m := re.fullmatch(r"Rule (\d+):?", line):
            at = int(m.group(1))
            out.setdefault(at, {})
            continue
        name, colon, value = line.partition(":")
        if at is None or not colon or name not in ("Test", "Passing"):
            raise Refused(f"{line[:40]!r} is no line built reads. Each rule comes as a \"Rule 1\" line, "
                          "then its \"Test:\" and \"Passing:\" lines.")
        out[at][name.lower()] = value.strip()
    return out


def verdicts(it: dict, lines: list, verb: str) -> list:
    """One verdict per place of the flow's card, from its "Place:" lines, in
    the card's order, or Refused naming each fault at once: a place with no
    verdict, a verdict naming no place, one given twice, a verdict but right,
    fixed or none, a fixed one saying nothing it does now, and another
    saying something. A card listing no places is refused alone."""
    names = card_places(it["flow"]["card"])
    if not names:
        raise Refused(f"{it['title']} {verb}: its card lists no places.")
    given = [place_line(line[len(PLACE):], names) for line in lines]
    faults, seen = [], set()
    for p in given:
        name = p["place"]
        if name not in names:
            faults.append(f"{name!r} is no place its card lists")
        elif name in seen:
            faults.append(f"{name!r} holds two verdicts")
        elif p["verdict"] not in VERDICTS:
            faults.append(f"{name!r} reads {p['verdict']!r}, and a verdict reads {listed(VERDICTS)}")
        elif p["verdict"] == "fixed" and not p["now"]:
            faults.append(f"{name!r} reads fixed, and says nothing it does now")
        elif p["verdict"] != "fixed" and p["now"]:
            faults.append(f"{name!r} reads {p['verdict']}, and only a fixed verdict says what it does now")
        seen.add(name)
    faults += [f"{name!r} holds no verdict" for name in names if name not in seen]
    if faults:
        raise Refused(f"{it['title']} {verb}: " + "; ".join(faults) + ".")
    return sorted(given, key=lambda p: names.index(p["place"]))


def placed_line(k: int) -> str:
    return f"each of its {k} places beside its verdict" if k != 1 else "its place beside its verdict"


def build_flow(folder: str, flow: str, text: str) -> list:
    """Each rule's test and its passing line are kept, and each place of
    its card with its verdict, and the state moves from ruled to built.
    Refused while an open question holds no step it waits on, each named
    with end and until, which settle it; while a rule has no test or no
    passing line, each named, then
    while any place has no verdict, as verdicts() refuses. Each build asks
    every place again: the verdicts of a build before it never stand. A
    marked flow built, or its marked group's last flow, lifts the now
    mark."""
    with locked(folder):
        items, _ = read(folder)
        i = _flow(items, flow)
        it = items[i]
        if it["state"] != "ruled":
            raise Refused(f"{it['title']} reads {it['state']}: "
                          + ("it is already built." if it["state"] == "built" else "rule it first."))
        _still(it, "built")
        if bare := [str(q["n"]) for q in it["flow"]["questions"] if q["open"] and not q.get("until")]:
            many = len(bare) > 1
            raise Refused(f"{it['title']} cannot be built: question{'s' if many else ''} "
                          + listed(bare).replace(" or ", " and ") + f" wait{'' if many else 's'} with no step. "
                          + f"End {'each' if many else 'it'} with its ending, through `agenda.py end`, "
                          "or name the step it waits on, through `agenda.py until`.")
        rows = (text or "").splitlines()
        places = [r.strip() for r in rows if r.strip().startswith(PLACE)]
        given = tested("\n".join(r for r in rows if not r.strip().startswith(PLACE)))
        rules = {r["n"]: r for r in it["flow"]["rules"]}
        for n, got in given.items():
            if n not in rules:
                raise Refused(f"{it['title']} holds no rule {n}.")
            rules[n].update({k: v for k, v in got.items() if v})
        for r in it["flow"]["rules"]:
            for field, said_as in (("test", "no test"), ("passing", "no passing line")):
                if not r[field]:
                    raise Refused(f"{it['title']} cannot be built: rule {r['n']} has {said_as}.")
        it["flow"]["places"] = verdicts(it, places, "cannot be built")
        it["state"] = "built"
        _write(folder, i, it)
        k = len(it["flow"]["rules"])
        return [f"{it['title']} reads built, " + ("with no rule" if not k else
                                                    "its rule beside its test and its passing line" if k == 1 else
                                                    f"each of its {k} rules beside its test and its passing line")
                + f", and {placed_line(len(it['flow']['places']))}."] + _lift(folder, items, i)


def add_places(folder: str, flow: str, text: str) -> list:
    """A built flow holding no verdict, built before the build asked its
    places, takes one per place of its card, from stdin's "Place:" lines,
    as verdicts() reads them. Refused for a flow not built, or one already
    holding verdicts: those change only with its next build."""
    with locked(folder):
        items, _ = read(folder)
        i = _flow(items, flow)
        it = items[i]
        if it["state"] != "built":
            raise Refused(f"{it['title']} reads {it['state']}: its places' verdicts come with built.")
        if it["flow"]["places"]:
            raise Refused(f"{it['title']} already holds its places' verdicts: they change only with its next build.")
        rows = [r.strip() for r in (text or "").splitlines() if r.strip()]
        if wrong := next((r for r in rows if not r.startswith(PLACE)), None):
            raise Refused(f"{wrong[:40]!r} is no line places reads: each reads \"Place: Code · right\".")
        it["flow"]["places"] = verdicts(it, rows, "cannot take its verdicts")
        _write(folder, i, it)
        return [f"{it['title']} keeps {placed_line(len(it['flow']['places']))}."]


def both(words) -> str:
    """Words as a sentence joins them: "a, b and c"."""
    *rest, last = words
    return f"{', '.join(rest)} and {last}" if rest else last


def _touched(folder: str, items: dict, i: str, reason: str) -> list:
    """The flows a reopening's words name touched, each of its group's other
    flows named once, on its own line, as "FLOW · touched · why" or "FLOW ·
    untouched · why", already open or not. Refused for a line naming a flow
    outside its group, a flow named twice, and a flow left unnamed."""
    it = items[i]
    g = next(iter(placed(it, folder)), "") or ", ".join(it["topics"])
    others = [j for j in flows_of(items, g, folder) if j != i]
    named = {}
    for line in reason.splitlines():
        if not (m := TOUCH.fullmatch(line.strip())):
            continue
        try:
            j = find(items, m[1].strip())
        except Refused:
            j = m[1].strip()
        title = items[j]["title"] if j in items else j
        if j not in others:
            raise Refused(f"{title} is no other flow of {g}: a reopening of {it['title']} names only "
                          + (both([items[o]["title"] for o in others]) + "." if others else "its reason."))
        if j in named:
            raise Refused(f"A reopening names {title} once, never twice.")
        named[j] = m[2] == "touched"
    if lack := [items[o]["title"] for o in others if o not in named]:
        raise Refused(f"A reopening of {it['title']} names each other flow of {g}, a line each, as "
                      f"\"FLOW · touched · why\" or \"FLOW · untouched · why\": {both(lack)} "
                      + ("lacks" if len(lack) == 1 else "lack") + " one.")
    return [j for j in others if named[j]]


def _set(name: str) -> str:
    """A set in my references, as its path there, or "" when the name holds
    no "/" and so names an item. Refused: a path naming no set there."""
    name = (name or "").strip().rstrip("/")
    if "/" not in name:
        return ""
    if (not REFERENCES or name.startswith("/") or ".." in name.split("/") or re.search(r"\s", name)
            or not os.path.isdir(os.path.join(REFERENCES, name))):
        raise Refused(f"No set in my references is named {name!r}.")
    return name


def reopen(folder: str, flow: str, by: str, reason: str) -> list:
    """The state moves back to open, its reason and its cause kept: the flow
    that caused it, or a set in my references, as a new folder of my team's
    documents. Its words carry its reason, then one line per other flow of
    its group, as _touched() reads them. Each flow named touched reopens in
    the same run, with the same words and cause; one already open stays open."""
    with locked(folder):
        items, _ = read(folder)
        i = _flow(items, flow)
        it = items[i]
        if it["state"] == "open":
            raise Refused(f"{it['title']} already reads open.")
        if not by.strip():
            raise Refused("A reopening names the flow or the set that caused it, as --by FLOW or --by SET.")
        if b := _set(by):
            cause = f"the set {b}"
        else:
            b = find(items, by)
            if not items[b]["state"]:
                raise Refused(f"{items[b]['title']} is no flow: a flow reopens on what another flow found.")
            cause = items[b]["title"]
        reason = _text(reason, "A reopening's reason")
        if all(TOUCH.fullmatch(line.strip()) for line in reason.splitlines()):
            raise Refused("A reopening's reason comes first, then a line for each other flow of its group.")
        touched = [_flow(items, j) for j in _touched(folder, items, i, reason)]
        out = []
        for j in [i] + touched:
            if items[j]["state"] == "open":
                out.append(f"{items[j]['title']} already reads open: touched, it stays open.")
                continue
            items[j]["state"] = "open"
            items[j]["flow"]["reopened"].append({"date": today(), "by": b, "reason": reason})
            _write(folder, j, items[j])
            out.append(f"{items[j]['title']} reads open again, reopened by {cause}.")
        return out


def later(folder: str, flow: str, line: str, topics, by: str = "") -> list:
    """A part answered as all Phase 2: kept on the flow, and added as a
    Phase 2 item naming that flow, under `topics`. The line is the item's
    What, as "Decide, medium: what makes an upload large or unusual.". A
    built flow takes one only from a set in my references, `by`, as a new
    folder of my team's documents, and stays built."""
    with locked(folder):
        items, _ = read(folder)
        i = _flow(items, flow)
        it = items[i]
        source = _set(by)
        if by.strip() and not source:
            raise Refused(f"A part for Phase 2 names a set in my references, as --by SET: {by.strip()!r} is none.")
        if not source:
            _open_to_change(it)
        if "2" not in PHASES:
            raise Refused("This agenda has no Phase 2.")
        rows = [r.strip() for r in (line or "").strip().splitlines() if r.strip()]
        if len(rows) != 1:
            raise Refused("A part answered as all Phase 2 comes on stdin, as one line.")
        what = rows[0].removeprefix("What:").strip()
        why = f"{it['title']} answered this part as all Phase 2" + (f", from {source}." if source else ".")
        note = _shaped(f"What: {what}\nWhy: {why}")
        m = OPENING.match(what)
        title = what[m.end() - 1:].strip().rstrip(".")
        title = title[:1].upper() + title[1:]
        p = _free(items, title)
        tops = topics_of(topics)
        items[p] = {"title": title, "after": [], "topics": tops, "phase": "2", "colour": "", "state": "",
                    "note": note, "flow": None, "pointed": True}
        _write(folder, p, items[p])
        it["flow"]["later"].append({"date": today(), "item": p, "text": what})
        _write(folder, i, it)
        return [f"{it['title']} keeps it as all Phase 2.",
                f"Added {title} as {p}.md, under {', '.join(tops)}, in phase 2, waiting on nothing."]


def stop(folder: str, flow: str, text: str) -> list:
    """A part built behind a stop: where it stops, what a caller reads
    there, and what lifts it, each a line on stdin."""
    with locked(folder):
        items, _ = read(folder)
        i = _flow(items, flow)
        it = items[i]
        _open_to_change(it)
        got = {}
        for row in _text(text, "A stop").splitlines():
            name, colon, value = row.strip().partition(":")
            if colon and name in STOP_LINES and value.strip() and name not in got:
                got[name] = value.strip()
            else:
                got = {}
                break
        if set(got) != set(STOP_LINES):
            raise Refused("A stop comes as three lines: \"Where:\" it stops, \"Reads:\" what a caller reads there, "
                          "and \"Lifts:\" what lifts it, each once.")
        it["flow"]["stops"].append({"date": today(), **{n.lower(): got[n] for n in STOP_LINES}})
        _write(folder, i, it)
        return [f"{it['title']} keeps a stop at {got['Where']}: a caller reads {got['Reads']}, "
                f"and {got['Lifts']} lifts it."]


def set_card(folder: str, item: str, text: str) -> list:
    """A flow's card, replaced whole, under its note and its sections; or a
    phase's Verify item's, under its note. Refused for any other plain
    item, and a built flow."""
    with locked(folder):
        items, _ = read(folder)
        i = find(items, item)
        it = items[i]
        if it["state"]:
            _flow(items, i)
            _open_to_change(it)
        elif not verifies_phase(it):
            raise Refused(f"{it['title']} is no flow, nor a phase's Verify item: only those keep a card.")
        card = "\n".join(line.rstrip() for line in (text or "").strip().splitlines())
        if not card:
            raise Refused("A card comes on stdin, and it is empty.")
        if it["state"]:
            it["flow"]["card"] = card
        else:
            it["card"] = card
        _write(folder, i, it)
        n = len(card.splitlines())
        return [f"{it['title']}'s card is written, {n} line" + ("" if n == 1 else "s") + "."]


def label(line: str) -> str:
    """A card line's label: its words before their first colon, past its
    "- " and any bold, as "Tests" of "  - Tests: `host/lock.test.ts`.";
    "" for a line no label opens."""
    row = line.strip()
    if not row.startswith("- ") or ":" not in row:
        return ""
    return row[2:].partition(":")[0].strip().strip("*").strip()


def _test_file(folder: str, flow: str, rule: str, source: str, text: str, file: str) -> list:
    """A file's name inside a rule's Test line, replaced by its new name,
    stdin's one line, every other word kept, its source at the line's end.
    The rule's sentence and its Passing line never change. Refused for a
    name its Test line lacks."""
    with locked(folder):
        items, _ = read(folder)
        i = _flow(items, flow)
        it = items[i]
        r = _rule(it, rule)
        if file not in r["test"]:
            raise Refused(f"Rule {r['n']}'s Test line on {it['title']} names no {file!r}.")
        r["test"] = f"{r['test'].replace(file, text)} Corrected, from {source}."
        _write(folder, i, it)
        return [f"Rule {r['n']} on {it['title']}: its Test line names {text} for {file}, from {source}. "
                f"{it['title']} still reads {it['state']}."]


def fact(folder: str, flow: str, line: str, source: str, text: str, file: str = "") -> list:
    """One fact line of a flow's card, its words after its label replaced
    by stdin's one line, its source kept at its end, as "Corrected, from
    01:64.". It works on a flow open, ruled or built, and changes no rule,
    question, place verdict or state. Refused for a rule's line, a label
    the card lacks or holds twice, and text on more than one line. With
    FILE, LINE names a rule, as "Rule 7", and only FILE's name in its Test
    line changes: the file a Test line names is a fact, never the rule."""
    name = (line or "").strip()
    file = (file or "").strip()
    rule = re.fullmatch(r"rule (\d+)", name, re.I)
    if file and not rule:
        raise Refused("--file names a file inside a rule's Test line, as fact FLOW \"Rule 7\" --file OLD.")
    if file:
        source = _source(source, "A correction")
        rows = [r.strip() for r in (text or "").strip().splitlines() if r.strip()]
        if len(rows) > 1:
            raise Refused("A file's new name comes on stdin, as one line.")
        return _test_file(folder, flow, rule[1], source, _text("\n".join(rows), "A file's new name"), file)
    if re.fullmatch(r"(rule( \d+)?|test|passing|unagreed)", name, re.I):
        raise Refused(f"{name!r} is a rule, never a fact line: a rule changes only through a reopening.")
    source = _source(source, "A correction")
    rows = [r.strip() for r in (text or "").strip().splitlines() if r.strip()]
    if len(rows) > 1:
        raise Refused("A fact line comes on stdin, as one line.")
    text = _text("\n".join(rows), "A fact line")
    with locked(folder):
        items, _ = read(folder)
        i = _flow(items, flow)
        it = items[i]
        lines = it["flow"]["card"].splitlines()
        hit = [k for k, row in enumerate(lines) if label(row).lower() == name.lower()]
        if not hit:
            raise Refused(f"{it['title']}'s card holds no line {name!r}.")
        if len(hit) > 1:
            raise Refused(f"{it['title']}'s card holds {len(hit)} lines {name!r}: a correction names one.")
        row = lines[hit[0]]
        head = row[:row.index(":") + 1]
        lines[hit[0]] = f"{head} {text} Corrected, from {source}."
        it["flow"]["card"] = "\n".join(lines)
        _write(folder, i, it)
        return [f"{it['title']}'s {label(row)} line is corrected, from {source}. It still reads {it['state']}."]


# The old login words, by session 15's wave 12, item 32: an account's holder logs in and logs out.
# A word joined on by a hyphen is no login word: a file's name keeps it.
OLD_LOGIN = re.compile(r"(?<![A-Za-z_])(sign|signed|signing)([ -])(in|out)(s?)(?![A-Za-z_-])", re.I)
TWIN = {"sign": "log", "signed": "logged", "signing": "logging"}
# A file's path, never changed: code/checks/lock.test.ts, or 031-sign-in.sql.
PATH = re.compile(r"[\w.@~-]*/[\w.@~/-]*|[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,4}\b")


def _cased(old: str, new: str) -> str:
    """NEW in OLD's case: all capitals, a capital first, or none."""
    return new.upper() if old.isupper() else new[:1].upper() + new[1:] if old[:1].isupper() else new


def _twin(m) -> str:
    """One old login word's twin: sign in → log in, a sign-in → a login, signed out → logged out."""
    stem, sep, word, s = m.groups()
    if stem.lower() == "sign" and sep == "-":
        return _cased(m[0], f"log{word}{s}".lower())
    return _cased(stem, TWIN[stem.lower()]) + sep + word + s


def swap_login(text: str, kept=()) -> tuple:
    """TEXT, its old login words swapped for their twins, but inside a
    file's path or one of KEPT, the titles rename changes; and each of
    KEPT met in it."""
    spans, met = [m.span() for m in PATH.finditer(text)], []
    for t in kept:
        for m in re.finditer(re.escape(t), text):
            spans.append(m.span())
            met.append(t)
    return OLD_LOGIN.sub(lambda m: m[0] if any(a < m.end() and m.start() < b for a, b in spans) else _twin(m),
                         text), met


def login_words(folder: str, flow: str, source: str) -> list:
    """A flow's old login words swapped for their twins, on a flow open,
    ruled or built: in its questions, their endings and steps, its rules,
    their Test and Passing lines, its places and its card. Never its
    title, any item's title, nor a file's path. No state changes. Its
    source is kept as reword and rephrase keep theirs: a changed rule's
    source becomes it, a changed question's text ends "Reworded, from
    15:32.", a changed card line or place ends the same. Returns each
    changed line, old then new. Refused with no source, and for a flow
    holding none of the words, writing nothing."""
    source = _source(source, "A login-words swap")
    mark = f"Reworded, from {source}."
    with locked(folder):
        items, _ = read(folder)
        i = _flow(items, flow)
        it, title = items[i], items[i]["title"]
        kept = sorted((o["title"] for o in items.values() if OLD_LOGIN.search(o["title"])), key=len, reverse=True)
        out, met = [], []

        def swap(text: str, where: str = "") -> str:
            new, seen = swap_login(text, kept)
            met.extend(seen)
            out.extend(line for was, now in zip(text.split("\n"), new.split("\n")) if was != now and where
                       for line in (f"{where}, was: {was}", f"{where}, now: {now}"))
            return new

        for q in it["flow"]["questions"]:
            n = len(out)
            q["text"] = swap(q["text"], f"Question {q['n']}")
            for key, name in (("ending", "ending"), ("until", "step")):
                if q[key]:
                    q[key]["text"] = swap(q[key]["text"], f"Question {q['n']}'s {name}")
            if len(out) > n and not q["text"].endswith(mark):
                q["text"] += f"\n\n{mark}"
        for r in it["flow"]["rules"]:
            n = len(out)
            r["text"] = swap(r["text"], f"Rule {r['n']}")
            for name in ("Test", "Passing"):
                if r[name.lower()]:
                    r[name.lower()] = swap(r[name.lower()], f"Rule {r['n']}'s {name} line")
            if len(out) > n:
                r["source"] = source
        for p in it["flow"]["places"]:
            was, now = place_text(p), p["now"]
            p["place"], p["now"] = swap(p["place"]), swap(p["now"])
            if place_text(p) != was:
                p["now"] += f" {mark}" if p["now"] != now else ""
                out += [f"Places, was: {was}", f"Places, now: {place_text(p)}"]
        rows = it["flow"]["card"].split("\n")
        for k, row in enumerate(rows):
            if (new := swap(row)) != row:
                rows[k] = f"{new} {mark}"
                out += [f"Card, was: {row}", f"Card, now: {rows[k]}"]
        it["flow"]["card"] = "\n".join(rows)
        own = [f"Its own title still reads {title}: rename changes it."] if OLD_LOGIN.search(title) else []
        if not out:
            raise Refused(" ".join([f"{title} holds none of the old login words: nothing is written.", *own]))
        _write(folder, i, it)
        return [f"{title}'s login words are swapped for their twins, from {source}. It still reads {it['state']}.",
                *out, *(f'Kept: "{t}", an item\'s title: rename changes it.' for t in dict.fromkeys(met) if t != title),
                *own]


def standing(folder: str, n: str, source: str, text: str) -> list:
    """Standing rule N's text, replaced in the README, under STANDING: its
    number kept, SOURCE written in its brackets. Refused for a number the
    README does not hold, no source, or a text not on one line."""
    source = " ".join((source or "").split())
    if not source:
        raise Refused("A standing rule names its source, as --source 64.")
    rows = [r.strip() for r in (text or "").strip().splitlines() if r.strip()]
    if len(rows) != 1:
        raise Refused("A standing rule comes on stdin, as one line.")
    path = os.path.join(folder, README)
    with locked(folder):
        start(folder)
        with open(path, encoding="utf-8") as f:
            lines = f.read().split("\n")
        at = lines.index(STANDING) if STANDING in lines else len(lines)
        end = next((k for k in range(at + 1, len(lines)) if lines[k].startswith("## ")), len(lines))
        hit = next((k for k in range(at + 1, end) if re.match(rf"{re.escape(str(n).strip())}\. ", lines[k])), None)
        if hit is None:
            raise Refused(f"The README holds no standing rule {str(n).strip()}.")
        lines[hit] = f"{str(n).strip()}. {rows[0]} ({source})"
        registry.write_whole(path, "\n".join(lines))
        return [f"Standing rule {str(n).strip()} is written, from {source}."]


def add_group(folder: str, name: str, colour: str = "") -> list:
    """A new group, last in topics.json's groups. A folder with no
    topics.json takes one holding the project's own topics, then it."""
    with locked(folder):
        path = os.path.join(folder, TOPICS_FILE)
        name = " ".join((name or "").split())
        if not slug(name):
            raise Refused("A group needs a name with a letter or a digit in it.")
        if colour and not COLOUR.fullmatch(colour):
            raise Refused(f"{colour!r} is no colour: a colour reads as #94a3b8.")
        found, unread = groups(folder)
        if unread:
            raise Refused(unread)
        if group(name, folder) or topic(name):
            raise Refused(f"{name!r} is already a {'group' if group(name, folder) else 'topic'}.")
        try:
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
        except FileNotFoundError:
            d = {"topics": [{"name": n, "colour": c} for n, c in TOPICS], "screens": list(SCREENS),
                 "phases": list(PHASES), "headings": HEADINGS}
        except (OSError, ValueError) as e:
            raise Refused(f"{TOPICS_FILE} cannot be read: {e}.")
        d.setdefault("groups", []).append({"name": name, **({"colour": colour} if colour else {})})
        registry.write_whole(path, dumped(d))
        return [f"Added group {name}, {len(d['groups'])} of {len(d['groups'])}."]


def dumped(d: dict) -> str:
    """topics.json as the project writes it: each topic and group on its
    own line."""
    def rows(key: str) -> str:
        return ",\n".join(f"    {json.dumps(x, ensure_ascii=False)}" for x in d[key])
    parts = [f'  "{k}": [\n{rows(k)}\n  ]' if k in ("topics", "groups") else f'  "{k}": {json.dumps(v, ensure_ascii=False)}'
             for k, v in d.items()]
    return "{\n" + ",\n".join(parts) + "\n}\n"
