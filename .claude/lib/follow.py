#!/usr/bin/env python3
"""follow.py — what a seat follows, and how its follows and drives keep their place.

A seat follows a session to answer each of its turns in its own role,
never typing into it: the follow skill. Each follow sits in the seat's own
folder, FILE, beside lib/successor.py's driving.json:

  {"10": {"for": "approve checks 16 to 24", "ends": "10 sends 11 its next journey",
          "taken": "2026-10-29T17:02:11", "title": "10-search-lead",
          "session": "<its session id>", "bookmark": "2026-10-29T17:01:40"}}

The seat's folder holds it, so a handover of the seat keeps it, and a new
claim of the number sweeps it. following() is what the advisor's panel
reads for Following.

A record names a session by number, and numbers are reused. same() tells
the session a record took from another on the same number: by its session
id, followed through the seat's handover copies. A successor takes its
seat by keep, and reads copies of its predecessor's conversation, each
naming the transcript it came from. A new claim sweeps the folder, copies
and all.

A bookmark is the newest turn already read. The one wait, tools/transcript.py
wait with no session named, keeps each next bookmark as read by its own
session as it returns: read(), with the file the wake's words went to, and when.
Its next arming by that same session proves those turns were answered,
once the seat read that file after the wake, lib/wake.py's opened(), and
only then does the bookmark move: armed(). A wake never read keeps its
bookmark, and its finish is told again at once: its record keeps "told",
the bookmark that wake read to. A wake whose file no path names moves it
as before. A successor arming it drops what its predecessor read, and
reads it again. A drive's record keeps "past" the same way: the mission's
session its lead was woken on at lib/context.py's DRIFT, and the file that
wake's words went to. Never read, it is dropped, and the lead woken again.

My advisor, asked to follow by the my-advisor skill, follows only what a
session waits on me for: its record adds "on": "waves", and "wave", the
newest wave number already seen, which moves as its bookmark does. A
turn wakes it when it wrote a newer wave, its move is a Ruling, an
Action or an Answer, or it ended after the helper's own Action naming
it: wakes(). Such a move a message overtook counts too: overtaken(). Any
other finish moves its bookmark there, quietly. Idle never wakes it. It
follows only while its main session drives no other: drives(). Once
that session takes a drive, the wait releases the helper, which waits
for my call.

Imported, never run.
"""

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

FILE = "following.json"

# The head of a handover copy names the transcript it was copied from:
# transcripts.copy()'s.
COPIED = re.compile(r"^Transcript: .*/([0-9a-f-]{36})\.jsonl$", re.M)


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
    """A records file written whole at once, so a reader never sees half.
    None left → the file goes."""
    if d:
        registry.write_whole(p, json.dumps(d, indent=1) + "\n")
        return
    try:
        os.remove(p)
    except OSError:
        pass


@contextlib.contextmanager
def editing(mm: str):
    """Seat MM's records, edited by one writer at a time: a press taking a
    session while the wait keeps what it read never loses either."""
    os.makedirs(registry.folder(mm), exist_ok=True)
    fd = os.open(registry.folder(mm), os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def update(mm: str, p: str, change) -> dict:
    """change(entries) on the records file p of seat MM, under its lock.
    Returns the entries as written."""
    with editing(mm):
        d = records(p)
        change(d)
        put(p, d)
    return d


def copied(nn: str) -> set:
    """Every session whose conversation seat NN's handover copies hold, by id."""
    import handover  # handover imports successor, which imports this
    folder = os.path.join(registry.folder(nn), handover.HANDOVERS)
    found = set()
    for name in registry.listing(folder):
        try:
            with open(os.path.join(folder, name)) as f:
                head = f.read(2048)
        except OSError:
            continue
        if got := COPIED.search(head):
            found.add(got.group(1))
    return found


def same(kept: dict, rec: dict | None, nn: str) -> bool:
    """Whether the session holding NN now, `rec`, is the one a record took:
    that session, or its handover's successor. A record keeping no session
    id holds nobody."""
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
    """Session NN's bookmark `back` turns before its newest: 0 reads only
    what comes next, 1 its newest turn too. "" reads from its first turn."""
    rec = registry.entries().get(nn) or {}
    said = transcripts.turns(rec["transcript"], nn) if os.path.isfile(rec.get("transcript", "")) else []
    return said[-1 - back][3] if len(said) > back else ""


def answered(mm: str, r: dict, mark: str) -> bool:
    """Whether I wrote to seat MM after its followed session's last turn
    read, `mark`, and after the follow was taken: I saw what it waits on,
    so its idle wakes stop. Its new turns still wake MM."""
    path = (registry.entries().get(mm) or {}).get("transcript", "")
    said = transcripts.turns(path, mm) if os.path.isfile(path) else []
    after = max(mark, r.get("taken", ""))
    return any(t[0] == "User" and t[3] > after for t in said)


def identity(nn: str) -> dict:
    """What a record keeps of session NN, so a reused number never passes for it."""
    rec = registry.entries().get(nn) or {}
    return {"title": rec.get("title", nn), "session": rec.get("session_id", "")}


def following(mm: str, held: dict | None = None) -> dict:
    """What seat MM follows now, by number: each entry whose session still
    holds its number. A session stopped, or another on its number, drops out."""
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
    """What session NN closed or reported, as one mark: its newest wave,
    whether that wave is closed, when its report was last written, and
    each session it drives, by its session id. A turn that changes it did
    new work, whatever its move says. A team's lead writes no wave and no
    report: the session it closed, and the next it launched on that
    number, are its work."""
    import successor  # successor imports this
    k, _, head, _ = waves.newest(nn)
    try:
        wrote = os.path.getmtime(os.path.join(registry.folder(nn), REPORT))
    except OSError:
        wrote = 0
    drives = " ".join(f"{n}:{r.get('session', '')}" for n, r in sorted(successor.taken(nn).items()))
    return f"wave {k} closed {head.get('closed', '')} · report {wrote} · drives {drives}"


def replied(mm: str, nn: str, r: dict) -> bool:
    """Whether driver MM typed into session NN after the ask its record `r`
    keeps, read at its `asked`: that ask is answered, so the same words
    after it are a new ask. A record keeping no `asked` proves no silence."""
    import successor  # successor imports this
    path = (registry.entries().get(nn) or {}).get("transcript", "")
    if not r.get("asked") or not os.path.isfile(path):
        return True
    theirs = successor.typed_by(mm, nn)
    return any(t[0] == "User" and t[3] > r["asked"] and successor.plain(" ".join(t[2])) in theirs
               for t in transcripts.turns(path, nn))


def repeats(mm: str, nn: str, r: dict, f: dict) -> bool:
    """Whether driven session NN's finish only repeats the ask its driver
    MM already read, kept in its record `r`: an ask, its move that same
    move, nothing closed or reported since, work()'s, and no answer typed
    by MM since, replied()'s. A finish that reports or ends on a stop,
    done, is always new."""
    return (f["kind"] == "asking" and bool(r.get("move")) and move_of(f) == r["move"]
            and r.get("work") == work(nn) and not replied(mm, nn, r))


# Sessions a text names: "session 01", "sessions 40, 01 and 42", "seat 01",
# "sessions 21 to 24", "sessions 40 or 41". Every reader of them reads here.
NAMED = re.compile(r"\b(?:sessions?|seats?)\s+(\d{2}(?:(?:\s*,\s*|,?\s+(?:and|or|to)\s+|\s*[–-]\s*)\d{2})*)\b",
                   re.I)


def sessions(text: str) -> list:
    """Every session number a text names, once each, in order. A range
    counts each in it: "sessions 21 to 24" is four."""
    return sorted({f"{n:02d}" for m in NAMED.finditer(text) for n in items.numbers(m.group(1))})


def names(nn: str, move: str) -> bool:
    """Whether a move names session NN: by "session 01" and its plurals, or
    by its title, 01-advisor. A bare number never does: "in 40 minutes"
    names nobody."""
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
    """Whether driven session NN's finish is a Wait its driver ME never
    hears: its move names not ME, and it wrote no report since its bookmark
    `since`. A Wait naming another session is its own, as one on its own
    missions, and so is one on a command of its own still running. A Wait
    naming no session waits on ME: in a driven session, "you" is its
    driver. On 27 November session 08's "Wait: your last step comes next."
    left it and session 01 waiting on each other. A report always wakes
    its driver: names are written many ways, and the report never misses."""
    move = f.get("move") or ""
    if f["kind"] != "waits" or names(me, move) or reported(nn, since):
        return False
    return bool(sessions(move)) or bool(TITLED.search(move)) or working(nn)


# A session named by its title, as 08-apply-flow-groups.
TITLED = re.compile(r"(?<![\w-])\d{2}-[a-z]", re.I)


def working(nn: str) -> bool:
    """Whether session NN runs a command of its own in the background, its wait aside."""
    import wake  # wake's own imports reach this module's, so it is named at the first ask
    rec = registry.entries().get(nn) or {}
    return wake.working(registry.pid_of(rec, registry.claude_records()))


def held(mm: str, nn: str, r: dict) -> bool:
    """Whether driven session NN sits idle on the ask its driver MM already
    read, kept in its record `r`: its last move is that move, a Ruling, an
    Action or an Answer, nothing closed or reported since, work()'s, and
    no answer typed by MM since, replied()'s. Its idle reminder adds
    nothing new."""
    path = (registry.entries().get(nn) or {}).get("transcript", "")
    if not r.get("move") or not ASKS.match(r["move"]) or not os.path.isfile(path):
        return False
    return (move_of({"move": transcripts.last_said(path)[2]}) == r["move"] and r.get("work") == work(nn)
            and not replied(mm, nn, r))


def wakes(nn: str, r: dict, f: dict) -> bool:
    """Whether a helper's finish of its main session NN wakes it: a newer
    wave than its record `r` saw, a move that waits on me, or a turn ended
    after its own Action naming NN, as helped() marks it."""
    return newest_wave(nn) > r.get("wave", 0) or asks(f) or bool(f.get("acted"))


def helped(mm: str, nn: str, f: dict, since: str) -> dict:
    """Session NN's finish `f` as its helper MM hears it: an ask a message
    overtook, overtaken()'s, or marked "acted", acted()'s, or as it is."""
    f = overtaken(nn, f, since)
    return {**f, "acted": True} if not asks(f) and acted(mm, nn, f) else f


# A move handing me an act, which another session may take.
ACTION = re.compile(r"^action\b", re.I)


def acted(mm: str, nn: str, f: dict) -> bool:
    """Whether session NN ended a turn after helper MM's own last move, an
    Action naming NN. I may have done it: MM reads the turn, and its red
    ends. On 2 December session 02 read red for 26 minutes, then 44, after I
    had done what its Action asked."""
    path = (registry.entries().get(mm) or {}).get("transcript", "")
    if f["kind"] not in ("waits", "asking", "done") or not f["at"] or not os.path.isfile(path):
        return False
    _, at, said = transcripts.last_said(path)
    return bool(ACTION.match(said)) and names(nn, said) and f["at"] > transcripts.stamp(at)


def overtaken(nn: str, f: dict, since: str) -> dict:
    """Session NN's finish `f` as a helper hears it: the newest turn closed
    since its bookmark `since` that waits on me, when `f` is none. A message
    landing as a turn ends opens the next at once, and `f` reads the newest
    turn alone. On 2 December session 05's Ruling at 15:26:01 was lost so."""
    import finish  # finish's own imports reach this module's, so it is named at the first ask
    path = (registry.entries().get(nn) or {}).get("transcript", "")
    if f["kind"] not in ("working", "idle", "waits", "asking", "done") or asks(f) or not os.path.isfile(path):
        return f
    missed = [(at, said) for at, said in transcripts.closed(path, since) if ASKS.match(said)]
    if not missed:
        return f
    at, said = missed[-1]
    return {**finish.found("asking", at, move=said), "overtaken": True}


def drives(nn: str, held: dict | None = None) -> list:
    """Each session NN drives now, by number: a helper of NN follows it
    only while this is empty."""
    import successor  # successor imports this
    held = registry.entries() if held is None else held
    return sorted(n for n, r in successor.taken(nn).items() if n != nn and same(r, held.get(n), n))


def said(numbers: list) -> str:
    """Sessions named in words: session 50, sessions 50 and 60, sessions 50, 60 and 70."""
    if len(numbers) == 1:
        return f"session {numbers[0]}"
    return f"sessions {', '.join(numbers[:-1])} and {numbers[-1]}"


def take(mm: str, nn: str, why: str, ends: str, on_waves: bool = False) -> dict:
    """Seat MM follows NN, for `why`, until `ends`: each turn, or with
    `on_waves` only what it waits on me for. A follow taken again keeps its
    bookmark and what its wait read, and takes the new words. A new one reads only the turns
    after NN's newest. Returns the entry."""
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
    """The one wait returned: each session's next bookmark, and what else
    it saw in `seen`, a waves follow's newest wave or a drive's last move
    and work, and the file the wake's words went to, "out", and when,
    "woke", kept as read by session `sid`, never yet moved."""
    def change(d):
        for n, to in marks.items():
            if n in d:
                d[n]["read"] = {"to": to, "by": sid, **((seen or {}).get(n) or {})}
    update(mm, p, change)


def armed(mm: str, p: str, sid: str) -> dict:
    """The one wait arms again: what session `sid` read moves its bookmark,
    since it answered it, once the seat read that wake's file. A wake it
    never read keeps the bookmark, and keeps as "told" where that wake read
    to. What another session read, a predecessor's, is dropped, so its
    successor reads those turns again. Returns each session whose wake was
    never read, with the file it went to."""
    import wake  # wake's own imports reach this module's, so it is named at the first ask
    seat = (registry.entries().get(mm) or {}).get("transcript", "")
    unread = {}

    def change(d):
        unread.clear()
        for n, r in d.items():
            if unproven(r):
                p = r["past"]
                if p.get("by") == sid and (not p.get("out") or wake.opened(seat, p["out"], p.get("woke", 0))):
                    p["seen"] = True
                else:
                    r.pop("past")
            got = r.pop("read", None)
            if not (isinstance(got, dict) and got.get("by") == sid and got.get("to")):
                continue
            if got.get("out") and not wake.opened(seat, got["out"], got.get("woke", 0)):
                r["told"] = got["to"]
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
    if any("read" in r or unproven(r) for r in records(p).values()):
        update(mm, p, change)
    return unread


def unproven(r: dict) -> bool:
    """Whether a drive's record keeps a wake at context.DRIFT its lead is not yet proven to have read."""
    return isinstance(r.get("past"), dict) and not r["past"].get("seen")
