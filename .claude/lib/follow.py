#!/usr/bin/env python3
"""follow.py — what a seat follows, and how its follows and drives keep their place."""

import contextlib
import fcntl
import json
import os
import re
import time

import items
import registry
import transcripts
import waves

# In the seat's own folder, so a handover keeps it and a new claim of the number sweeps it.
FILE = "following.json"

# A transcript's file name: its session's id.
SESSION_ID = re.compile(r"([0-9a-f-]{36})\.jsonl")


def path(mm: str) -> str:
    """Seat MM's follows."""
    return os.path.join(registry.folder(mm), FILE)


def records(p: str) -> dict:
    """A records file's entries by number, or {} when it holds none."""
    try:
        with open(p) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    if not isinstance(got, dict):
        return {}
    return {n: r for n, r in got.items() if re.fullmatch(r"\d{2}", n) and isinstance(r, dict)}


def put(p: str, d: dict) -> None:
    """A records file written whole at once, so a reader never sees half; none left, it goes."""
    if d:
        registry.write_whole(p, json.dumps(d, indent=1) + "\n")
        return
    try:
        os.remove(p)
    except OSError:
        pass


@contextlib.contextmanager
def editing(mm: str):
    """Seat MM's records, edited by one writer at a time, so a press and the wait never lose each other's."""
    os.makedirs(registry.folder(mm), exist_ok=True)
    fd = os.open(registry.folder(mm), os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def update(mm: str, p: str, change) -> dict:
    """change(entries) on seat MM's records file p, under its lock; returns the entries as written."""
    with editing(mm):
        d = records(p)
        change(d)
        put(p, d)
    return d


def copied(nn: str) -> set:
    """Every session whose conversation seat NN's handover copies hold, by id."""
    return {got.group(1) for path in transcripts.copied_from(nn)
            if (got := SESSION_ID.fullmatch(os.path.basename(path)))}


def same(kept: dict, rec: dict | None, nn: str) -> bool:
    """Whether `rec`, the session holding NN now, is the one a record took, or its successor."""
    # Numbers are reused: only the session id, followed through handover copies, tells them apart.
    sid = kept.get("session", "")
    if not rec or not sid:
        return False
    if rec.get("session_id") == sid:
        return True
    try:
        with open(os.path.join(registry.folder(nn), registry.RECORD)) as f:
            raw = json.load(f)
    except (OSError, ValueError):
        raw = {}
    return any(s == sid for s, _ in registry.chain(raw)) or sid in copied(nn)


def mark(nn: str, back: int = 0) -> str:
    """Session NN's bookmark `back` turns before its newest; "" reads from its first turn."""
    rec = registry.entries().get(nn) or {}
    said = transcripts.turns(rec["transcript"], nn) if os.path.isfile(rec.get("transcript", "")) else []
    return said[-1 - back][3] if len(said) > back else ""


def identity(nn: str) -> dict:
    """What a record keeps of session NN, so a reused number never passes for it."""
    rec = registry.entries().get(nn) or {}
    return {"title": rec.get("title", nn), "session": rec.get("session_id", "")}


def following(mm: str, held: dict | None = None) -> dict:
    """What seat MM follows now, by number: each entry whose session still holds its number."""
    held = registry.entries() if held is None else held
    return {n: r for n, r in records(path(mm)).items() if n != mm and same(r, held.get(n), n)}


def newest_wave(nn: str) -> int:
    """Session NN's newest wave number, 0 with none."""
    found = waves.waves(nn)
    return found[-1][0] if found else 0


# A move that waits on me, as .claude/rules/talking.md names them.
ASKS = re.compile(r"^(ruling|action|answer)\b", re.I)


def asks(f: dict) -> bool:
    """Whether a finish, lib/finish.py's, is a turn whose move waits on me."""
    return f["kind"] in ("asking", "done") and bool(ASKS.match(f.get("move") or ""))


def move_of(f: dict) -> str:
    """A finish's move, as a driver compares it: case and spacing aside."""
    return " ".join((f.get("move") or "").split()).lower()


# The report a session writes into its folder, by the session-report skill.
REPORT = "report.md"


def work(nn: str) -> str:
    """What session NN closed, reported or drives, as one mark; a turn changing it did new work."""
    # A team lead writes no wave nor report: the sessions it drives are its work.
    import successor  # successor imports this
    k, _, head, _ = waves.newest(nn)
    try:
        wrote = os.path.getmtime(os.path.join(registry.folder(nn), REPORT))
    except OSError:
        wrote = 0
    drives = " ".join(f"{n}:{r.get('session', '')}" for n, r in sorted(successor.taken(nn).items()))
    return f"wave {k} closed {head.get('closed', '')} · report {wrote} · drives {drives}"


def replied(mm: str, nn: str, r: dict) -> bool:
    """Whether driver MM typed into session NN after the ask record `r` keeps, so the same words are a new ask."""
    import successor  # successor imports this
    path = (registry.entries().get(nn) or {}).get("transcript", "")
    if not r.get("asked") or not os.path.isfile(path):
        return True  # no `asked` proves no silence
    theirs = successor.typed_by(mm, nn)
    return any(t[0] == "User" and t[3] > r["asked"] and successor.plain(" ".join(t[2])) in theirs
               for t in transcripts.turns(path, nn))


def repeats(mm: str, nn: str, r: dict, f: dict) -> bool:
    """Whether driven session NN's finish only repeats the ask driver MM already read, kept in `r`."""
    # A lead's missions come and go under one same Wait, so its drives are no news there.
    did = lambda mark: str(mark).rpartition(" · drives")[0] if f["kind"] == "waits" else mark
    return (f["kind"] in ("asking", "waits", "done") and bool(r.get("move")) and move_of(f) == r["move"]
            and did(r.get("work")) == did(work(nn)) and not replied(mm, nn, r))


# Sessions a text names: "session" or "seat", singular or plural, then two-digit numbers
# joined by commas, "and", "or", "to" or a dash. Every reader of them reads here.
NAMED = re.compile(r"\b(?:sessions?|seats?)\s+(\d{2}(?:(?:\s*,\s*|,?\s+(?:and|or|to)\s+|\s*[–-]\s*)\d{2})*)\b",
                   re.I)
# A session's wave or page, named by a Wait: no work that session runs.
PAGED = re.compile(r"\bsession \d{2}['’]s (?:wave|page)\b", re.I)


def sessions(text: str) -> list:
    """Every session number a text names, once each, in order, each number of a range counted."""
    return sorted({f"{n:02d}" for m in NAMED.finditer(text) for n in items.numbers(m.group(1))})


def names(nn: str, move: str) -> bool:
    """Whether a move names session NN, by NAMED or by its title; a bare number never does."""
    if re.search(rf"(?<![\w-]){nn}-[a-z]", move, re.I):
        return True
    return nn in sessions(move)


def reported(nn: str, since: str) -> bool:
    """Whether session NN wrote its report after the bookmark `since`."""
    try:
        wrote = os.path.getmtime(os.path.join(registry.folder(nn), REPORT))
    except OSError:
        return False
    return time.strftime(transcripts.STAMP, time.localtime(wrote)) > since


def aside(me: str, nn: str, f: dict, since: str) -> bool:
    """Whether driven session NN's finish is a Wait its driver ME never hears."""
    move = f.get("move") or ""
    # A report always wakes the driver, since names are written many ways; so does an answer to its own typing.
    if f["kind"] != "waits" or names(me, move) or reported(nn, since) or typed_since(me, nn, since):
        return False
    # A Wait naming no session waits on ME: in a driven session, "you" is its driver.
    return (bool(sessions(move)) or bool(TITLED.search(move)) or working(nn)
            or not ON_YOU.match(move) and woken(nn))


# A Wait opening on "you" or "your" waits on its driver, or on me through it.
ON_YOU = re.compile(r"^wait\W+your?\b", re.I)


def woken(nn: str) -> bool:
    """Whether a notice of session NN's own run or agent reached it since its last closed turn: it wakes itself next."""
    # The run ends a moment before the session's next turn opens: in between, its Wait reads as its finish.
    for d in reversed(transcripts.tail((registry.entries().get(nn) or {}).get("transcript", ""))):
        if d.get("type") == "system" and d.get("subtype") == "turn_duration":
            return False
        if d.get("turnOrigin") in transcripts.WAKES or (
                d.get("operation") == "enqueue" and str(d.get("content") or "").startswith(transcripts.NOTICES)):
            return True
    return False


def typed_since(mm: str, nn: str, since: str) -> bool:
    """Whether driver MM typed a line into session NN after the bookmark `since`."""
    import successor  # successor imports this
    path = (registry.entries().get(nn) or {}).get("transcript", "")
    if not since or not os.path.isfile(path):
        return False
    theirs = successor.typed_by(mm, nn)
    return bool(theirs) and any(d.get("type") == "user" and transcripts.stamp(d) > since
                                and successor.plain(transcripts.mine(d) or "") in theirs
                                for d in transcripts.records(path))


# A session named by its title, as 08-apply-flow-groups.
TITLED = re.compile(r"(?<![\w-])\d{2}-[a-z]", re.I)


def working(nn: str) -> bool:
    """Whether session NN runs a command of its own in the background, its wait aside."""
    import wake  # wake's own imports reach this module's, so it is named at the first ask
    rec = registry.entries().get(nn) or {}
    return wake.working(registry.pid_of(rec, registry.claude_records()))


def wakes(nn: str, r: dict, f: dict) -> bool:
    """Whether session NN's finish wakes its helper: a newer wave, a move waiting on me or naming it, or one acted on."""
    return newest_wave(nn) > r.get("wave", 0) or asks(f) or bool(f.get("named") or f.get("acted"))


def helped(mm: str, nn: str, f: dict, since: str) -> dict:
    """Session NN's finish `f` as its helper MM hears it: overtaken, marked "named" or "acted", or as it is."""
    f = overtaken(mm, nn, f, since)
    if asks(f):
        return f
    # In a chain of sessions, a finish naming the next one hands it the work.
    if names(mm, f.get("move") or ""):
        return {**f, "named": True}
    return {**f, "acted": True} if acted(mm, nn, f) else f


# A move handing me an act, which another session may take.
ACTION = re.compile(r"^action\b", re.I)


def acted(mm: str, nn: str, f: dict) -> bool:
    """Whether session NN ended a turn after helper MM's last move, an Action naming NN."""
    # I may have done that Action: MM reads the turn, so its red ends.
    path = (registry.entries().get(mm) or {}).get("transcript", "")
    if f["kind"] not in ("waits", "asking", "done") or not f["at"] or not os.path.isfile(path):
        return False
    _, at, said = transcripts.last_said(path)
    return bool(ACTION.match(said)) and names(nn, said) and f["at"] > transcripts.stamp(at)


def overtaken(mm: str, nn: str, f: dict, since: str) -> dict:
    """Session NN's finish `f`, or else the newest turn closed since `since` that waits on me or names helper MM."""
    # A message landing as a turn ends opens the next at once, and `f` reads the newest turn alone.
    import finish  # finish's own imports reach this module's, so it is named at the first ask
    path = (registry.entries().get(nn) or {}).get("transcript", "")
    if (f["kind"] not in ("working", "idle", "waits", "asking", "done") or asks(f) or names(mm, f.get("move") or "")
            or not os.path.isfile(path)):
        return f
    missed = [(at, said) for at, said in transcripts.closed(path, since) if ASKS.match(said) or names(mm, said)]
    if not missed:
        return f
    at, said = missed[-1]
    return {**finish.found("asking" if ASKS.match(said) else "waits", at, move=said), "overtaken": True}


def said(numbers: list) -> str:
    """Sessions named in words, the last joined by "and"."""
    if len(numbers) == 1:
        return f"session {numbers[0]}"
    return f"sessions {', '.join(numbers[:-1])} and {numbers[-1]}"


def take(mm: str, nn: str, why: str, ends: str, on_waves: bool = False) -> dict:
    """Seat MM follows NN for `why` until `ends`, with `on_waves` only what waits on me; returns the entry."""
    # Taken again, a follow keeps its bookmark and what its wait read.
    why, ends = " ".join(why.split()), " ".join(ends.split())
    rec = registry.entries().get(nn) or {}
    old = records(path(mm)).get(nn)
    keep = old if old and same(old, rec, nn) else None
    entry = {"for": why, "ends": ends, "taken": time.strftime(transcripts.STAMP), **identity(nn),
             "bookmark": keep.get("bookmark", "") if keep else mark(nn),
             **({"read": keep["read"]} if keep and "read" in keep else {})}
    if on_waves:
        entry.update({"on": "waves", "wave": keep.get("wave", 0) if keep and keep.get("on") == "waves"
                      else newest_wave(nn)})
    update(mm, path(mm), lambda d: d.update({nn: entry}))
    return entry


def release(mm: str, numbers: list) -> None:
    """Seat MM stops following each session."""
    update(mm, path(mm), lambda d: [d.pop(n, None) for n in numbers])


def read(mm: str, p: str, marks: dict, sid: str, seen: dict | None = None) -> None:
    """The one wait returned: each next bookmark and what it saw, kept as read by `sid`, not yet moved."""
    def change(d):
        for n, to in marks.items():
            if n in d:
                d[n]["read"] = {"to": to, "by": sid, **((seen or {}).get(n) or {})}
    update(mm, p, change)


def armed(mm: str, p: str, sid: str) -> dict:
    """The one wait arms again, moving each bookmark `sid` read; returns each wake never read, with its file."""
    # Arming again proves the turns answered, but only once the seat read that wake's file.
    import wake  # wake's own imports reach this module's, so it is named at the first ask
    seat = (registry.entries().get(mm) or {}).get("transcript", "")
    unread = {}

    def change(d):
        unread.clear()
        for n, r in d.items():
            got = r.pop("read", None)
            if not (isinstance(got, dict) and got.get("by") == sid and got.get("to")):
                continue  # a predecessor's read is dropped, so its successor reads those turns again
            if got.get("out") and not wake.opened(seat, got["out"], got.get("woke", 0)):
                r["told"] = got["to"]  # its finish is told again at once
                unread[n] = got["out"]
                continue
            r.pop("told", None)
            r["bookmark"] = got["to"]
            for k in ("wave", "move", "work"):
                if got.get(k):
                    r[k] = got[k]
            # When the kept move was read: replied() counts what its driver typed after.
            if got.get("move"):
                r["asked"] = got["to"]
    if any("read" in r for r in records(p).values()):
        update(mm, p, change)
    return unread
