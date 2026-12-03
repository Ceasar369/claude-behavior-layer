#!/usr/bin/env python3
"""successor.py — who hands each seat over, and when.

Whoever drives a seat hands it over. A driver nobody drives hands itself
over, and so does a seat that follows one: driving(). Every other seat
keeps its Handover page, and I press it there.

A driver is a seat that took a drive, written down at the take, or a
team lead whose drive is on. A wait proves nothing: a session may wait
on another only to read it. session-control's first step takes each
session through tools/successor.py's take: FILE, in the driver's own
folder, names it, with the topic of a partial drive, "" for a full one.
A partial drive answers on its topic alone, and closes the session only
when its topic names the close and I said yes. One driver per session: a
take of a session another seat drives is refused. Its Save lets go, or
its Close: release. drivers() answers who drives whom now, never another
session on a reused number. A team lead's drive holds what it names
even before its sessions are taken: driven().

A driver or a follower asks due() once each finish is handled, before it
arms its wait again, through tools/successor.py: for each session it
drives, then for itself. Each reads its context against the handover
threshold set on 1100/system, the same % and threshold the Handover page
reads. A driven session past it, its turn over, is handed over by its
driver, through lib/handover.py's hand(). A driver or a follower nobody
drives, past it, hands itself over through session-handover.

A session working one long turn reaches no finish. Past the wrap-up
threshold, hooks/wrap-up.py tells it, after each tool call, to finish its
step and end its turn. Its driver then hands it over. A driver or a
follower told so hands itself over once its step ends, never mid-turn.

A lead's working mission at context.DRIFT wakes it once, through its one
wait: drifts(). At context.SPLIT, due says to ask its thinker to split it.

A team lead's successor drives on with the drive its seat last took:
line(). Any other driver's successor arms the one wait again, on what
its seat took and follows, each on the bookmark its record keeps.

The drive is lib/drive.py's file, read through its reader.

Imported, never run.
"""

import os
import re
import shlex
import time

import context
import drive
import follow
import plans
import registry
import transcripts

# What a seat drives, in its own folder: each session by number, the topic
# of a partial drive or "" for a full one, when it was taken, and what
# lib/follow.py keeps for a follow too: its identity and its bookmark.
#   {"22": {"topic": "the awaiting wording", "taken": "2026-10-12T14:31:02",
#           "title": "22-copy-fix", "session": "<id>", "bookmark": "2026-10-12T14:30:40"}}
FILE = "driving.json"

# The one wait a seat runs, on every session it drives and follows, each
# on the bookmark its record keeps: tools/transcript.py's.
WAIT = "python3 .claude/tools/transcript.py wait --awake"

# A line typed into a pane through panes.py, as its typer's transcript shows it.
SAY = re.compile(r"panes\.py\s+say\b")
# A backtick or a $ a double-quoted line escapes, as the shell types it.
ESCAPED = re.compile(r"\\([`$])")


def plain(text: str) -> str:
    """A line, spacing aside."""
    return " ".join(text.split())


def shell_words(text: str) -> list | None:
    """TEXT's words as the shell reads them, or None when it cannot: a `;`,
    `&&` or `|` after a line ends it, and an escaped backtick or $ types as
    itself."""
    lex = shlex.shlex(text, posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    try:
        return [ESCAPED.sub(r"\1", w) for w in lex]
    except ValueError:
        return None


def said_to(words: list, nn: str) -> list:
    """Each line WORDS type into session NN, through `say --to NN --line …`."""
    out = []
    for i, w in enumerate(words[:-1]):
        if w == "say" and "--to" in words[i:] and "--line" in words[i:]:
            to, at = words.index("--to", i) + 1, words.index("--line", i) + 1
            if max(to, at) < len(words) and re.fullmatch(r"\d{1,2}", words[to]) and int(words[to]) == int(nn):
                out.append(words[at])
    return out


# A say's quoted --line text, read when no shell reading holds.
QUOTED = re.compile(r"""--line\s+(?:"((?:\\.|[^"\\])*)"|'([^']*)')""", re.S)


def said_in(command: str, nn: str) -> list:
    """Each line COMMAND types into session NN. Each say is read from its
    own first word, as far as reading it takes: no quote before it, an
    apostrophe in a heredoc, pairs with one in its line. A say to NN no
    reading holds still counts as the closer's: its quoted --line text."""
    out = []
    for hit in SAY.finditer(command):
        rest = command[hit.start():]
        ends = [i for i, c in enumerate(rest) if c == "\n"] + [len(rest)]
        read = next((w for e in ends if (w := shell_words(rest[:e])) is not None and said_to(w, nn)), None)
        if read is not None:
            out.append(said_to(read, nn)[0])
        elif re.match(rf"panes\.py\s+say\s+--to\s+0?{int(nn)}\b", rest) and (q := QUOTED.search(rest)):
            out.append(ESCAPED.sub(r"\1", q.group(1) if q.group(1) is not None else q.group(2)))
    return out


def typed_by(mm: str, nn: str) -> set:
    """Every line seat MM's transcript shows it typed into session NN,
    through `panes.py say --to NN --line …`, spacing aside. A close reads
    it, tools/successor.py's, and the one wait, lib/follow.py's replied()."""
    path = (registry.entries().get(mm) or {}).get("transcript", "")
    if not os.path.isfile(path):
        return set()
    found = set()
    for d in transcripts.records(path):
        for b in (d.get("message") or {}).get("content") or []:
            command = str((b.get("input") or {}).get("command", "")) if isinstance(b, dict) else ""
            if SAY.search(command):
                found |= {plain(line) for line in said_in(command, nn)}
    return found


def line(nn: str) -> str:
    """The line seat NN's successor drives on with, /1-team drive C1,
    while its drive is on. Empty when it drives nothing."""
    d = drive.read(nn)
    return f"{drive.DRIVE} {' '.join(drive.words(d))}" if drive.driving(d) and drive.words(d) else ""


def due(nn: str) -> tuple:
    """Seat NN's context and System's threshold, in whole percent, and
    whether it is handed over: (74, 70, True). A seat whose context reads
    nothing never is."""
    pct = context.percent(registry.entries().get(nn) or {}, registry.claude_records())
    limit = context.threshold()
    return pct, limit, pct is not None and pct >= limit


def mission(mm: str, nn: str, held: dict) -> bool:
    """Whether session NN is a mission of lead MM: on its plan, or extra
    work MM launched."""
    return (plans.owners(held).get(nn, ("", ""))[0] == mm
            or (held.get(nn) or {}).get("by") == mm and bool(plans.plan(mm).get("stages")))


def drifts(mm: str, nn: str, kept: dict, held: dict) -> int:
    """Mission NN's context, in whole percent, once at context.DRIFT and its
    lead MM was not yet woken on it, else 0. `kept` is MM's record of NN,
    whose "past" names the session it was woken on: a handed-over mission's
    next session is another."""
    rec = held.get(nn) or {}
    if (kept.get("past") or {}).get("session") == rec.get("session_id"):
        return 0
    pct = context.percent(rec, registry.claude_records()) or 0
    return pct if pct >= context.DRIFT and mission(mm, nn, held) else 0


def path(mm: str) -> str:
    """Seat MM's drives."""
    return os.path.join(registry.folder(mm), FILE)


def taken(mm: str) -> dict:
    """What seat MM took to drive: {"22": {"topic": "", "taken": T, ...}},
    or {} when it took nothing. Each entry also keeps lib/follow.py's
    identity and bookmark."""
    return {n: {**r, "topic": str(r.get("topic", "")), "taken": str(r.get("taken", ""))}
            for n, r in follow.records(path(mm)).items()}


def take(mm: str, numbers: list, topic: str = "") -> list:
    """Seat MM takes each session to drive: a full drive, or a partial one
    on `topic`. A session another seat drives is refused, and nothing is
    written. One it already drives keeps its topic, unless a new one is
    named: a successor arming its wait again changes nothing. A new drive
    reads from the session's newest turn, so one asking now is answered at
    once. The drive replaces the seat's follow of it. Returns each
    refusal, as (number, its driver). A thinker, its title ending
    `-thinker`, drives no session: each is refused, as (number, mm)."""
    held = registry.entries()
    if str(held.get(mm, {}).get("title", "")).endswith("-thinker"):
        return [(n, mm) for n in numbers]
    others = {n: by for n, by in driven_all(held).items() if by != mm}
    refused = [(n, others[n]) for n in numbers if n in others]
    if refused:
        return refused
    topic = " ".join(topic.split())

    def change(d):
        for n in numbers:
            kept = d.get(n)
            if kept and follow.same(kept, held.get(n), n):
                if topic:
                    kept["topic"] = topic
                continue
            d[n] = {"topic": topic, "taken": time.strftime(transcripts.STAMP),
                    **follow.identity(n), "bookmark": follow.mark(n, 1)}
    follow.update(mm, path(mm), change)
    follow.release(mm, numbers)
    return []


def release(mm: str, numbers: list) -> None:
    """Seat MM lets each session go: its Save ended a partial drive, its
    Close stopped it, or my stop line ended it."""
    follow.update(mm, path(mm), lambda d: [d.pop(n, None) for n in numbers])


# Seat MM's Close typing a session's stop, as session-control Step 5 types it.
CLOSE = re.compile(r"panes\.py say --to (\d{1,2})\b[^\n]*9-session-stop")


def letgo(mm: str, nn: str, point: str = "") -> str:
    """Why seat MM may let session NN go, or "" when nothing allows it.
    session-control allows four: a partial drive's close, my line "Stop
    driving session NN.", its Close, which typed NN's stop, or a point only
    I rule, named, where the drive steps back to me. A session stopped, or
    never driven, holds nothing to let go."""
    held = registry.entries()
    kept = taken(mm).get(nn)
    if kept is None:
        return "not driven"
    if kept["topic"]:
        return "a partial drive"
    if point.strip():
        return "a point only you rule"
    if not follow.same(kept, held.get(nn), nn):
        return "stopped"
    said = (held.get(mm) or {}).get("transcript") or ""
    if not os.path.isfile(said):
        return ""
    mine = re.compile(rf"\bstop driving session 0?{int(nn)}\b", re.I)
    for d in transcripts.records(said):
        if transcripts.stamp(d) < kept["taken"]:
            continue
        if mine.search(transcripts.mine(d)):
            return "your stop line"
        for b in (d.get("message") or {}).get("content") or []:
            if isinstance(b, dict) and b.get("type") == "tool_use":
                hit = CLOSE.search(str((b.get("input") or {}).get("command", "")))
                if hit and int(hit.group(1)) == int(nn):
                    return "its close"
    return ""


def drivers(held: dict | None = None) -> dict:
    """Each session a seat took to drive, by number, and the driver's seat:
    {"31": "30"}. A session no longer held drops out, and so does another
    session on its number. A handover's successor stays driven.
    `held` is registry.entries()."""
    held = registry.entries() if held is None else held
    return {n: mm for mm in held for n, r in taken(mm).items()
            if n != mm and follow.same(r, held.get(n), n)}


def topics(held: dict | None = None) -> dict:
    """The topic of each session driven partially, by number: {"22": "the
    awaiting wording"}. A full drive has none."""
    held = registry.entries() if held is None else held
    found = drivers(held)
    return {n: r["topic"] for mm in set(found.values()) for n, r in taken(mm).items()
            if found.get(n) == mm and r["topic"]}


def driven(nn: str, held: dict | None = None) -> str:
    """The seat driving session NN, or "" when none does.

    A seat that took it says so. A team lead's drive, while on, takes it
    too: by the whole plan, its stage's letter, or its mission's id.
    `held` is registry.entries().
    """
    held = registry.entries() if held is None else held
    return _seat(nn, drivers(held), plans.owners(held))


def driven_all(held: dict | None = None) -> dict:
    """driven() for every session at once, each driven one by number with
    its driver's seat: {"11": "10"}. 1100 marks each on its rail."""
    held = registry.entries() if held is None else held
    found, owned = drivers(held), plans.owners(held)
    return {nn: seat for nn in held if (seat := _seat(nn, found, owned))}


def _seat(nn: str, found: dict, owned: dict) -> str:
    """driven()'s answer, from drivers() and plans.owners() read once."""
    if seat := found.get(nn):
        return seat
    seat, k = owned.get(nn, ("", ""))
    d = drive.read(seat) if seat else {}
    if not drive.driving(d):
        return ""
    stages = plans.plan(seat).get("stages", [])
    letter = next((chr(65 + i) for i, s in enumerate(stages)
                   if any(m.get("id") == k for m in s.get("missions", []))), "")
    words = drive.words(d)
    return seat if drive.PLAN in words or k in words or letter in words else ""


def driving(nn: str, held: dict | None = None) -> bool:
    """Whether seat NN drives or follows others now: it took one, follows
    one, or its drive is on. Such a seat hands itself over."""
    return bool(watching(nn, held)) or drive.driving(drive.read(nn))


def watching(nn: str, held: dict | None = None) -> list:
    """Every session seat NN drives or follows now, by number: what its one
    wait covers."""
    held = registry.entries() if held is None else held
    found = {n for n, r in taken(nn).items() if n != nn and follow.same(r, held.get(n), n)}
    return sorted(found | set(follow.following(nn, held)))
