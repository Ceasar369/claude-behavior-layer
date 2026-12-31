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
# What an entry's "on" reads when its seat launched the session, launched(): one I work with myself is heard
# only at its stop, any other at its finish, its question and its break too. An advisor's --for me launch reads
# FINISH, and unheard() lets its questions pass, as one I work with myself.
STOP = "stop"
FINISH = "finish"
LAUNCH = (STOP, FINISH)

# A transcript's file name: its session's id.
SESSION_ID = re.compile(r"([0-9a-f-]{36})\.jsonl")


def path(mm: str) -> str:
    """Seat MM's follows."""
    return os.path.join(registry.folder(mm), FILE)


def records(p: str) -> dict:
    """A records file's entries by number, or {} when it holds none."""
    got = registry.kept(p, registry.loaded) or {}
    return {n: dict(r) for n, r in got.items() if re.fullmatch(r"\d{2}", n) and isinstance(r, dict)}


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
    path = transcripts.of(registry.entries().get(nn))
    said = transcripts.turns(path, nn) if os.path.isfile(path) else []
    return said[-1 - back][3] if len(said) > back else ""


def identity(nn: str) -> dict:
    """What a record keeps of session NN, so a reused number never passes for it."""
    rec = registry.entries().get(nn) or {}
    return {"title": rec.get("title", nn), "session": rec.get("session_id", "")}


def following(mm: str, held: dict | None = None) -> dict:
    """What seat MM follows now, by number: each entry whose session still holds its number."""
    # A launch is no follow I asked: no page shows one, and MM hands itself over no sooner.
    held = registry.entries() if held is None else held
    return {n: r for n, r in records(path(mm)).items()
            if n != mm and r.get("on") not in LAUNCH and same(r, held.get(n), n)}


def launches(mm: str) -> dict:
    """Each session seat MM launched and still hears, by number, stopped already or not."""
    return {n: r for n, r in records(path(mm)).items() if n != mm and r.get("on") in LAUNCH}


def hears(mm: str, nn: str, held: dict) -> bool:
    """Whether seat MM's one wait hears session NN's finish: MM drives it, follows it, or launched it to work alone."""
    import successor  # successor imports this
    kept = {**records(path(mm)), **successor.taken(mm)}.get(nn)
    return bool(kept) and kept.get("on") != STOP and same(kept, held.get(nn), nn)


def newest_wave(nn: str) -> int:
    """Session NN's newest wave number, 0 with none."""
    found = waves.waves(nn)
    return found[-1][0] if found else 0


# A move that waits on me, as .claude/moments/talking.md names them.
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
    path = transcripts.of(registry.entries().get(nn))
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


def aside(me: str, nn: str, r: dict, f: dict, since: str) -> bool:
    """Whether driver ME does not move next on driven session NN's finish: an ask I answer, a note, a Wait on another hand."""
    move = PAGED.sub("", f.get("move") or "")
    # A report always wakes the driver, since names are written many ways.
    if f["kind"] not in ("asking", "waits", "note") or reported(nn, since):
        return False
    if f["kind"] == "note":
        return not (names(me, move) and WAITING.search(move))
    if names(me, move):
        # Named only after the Wait's first step, ME moves once that step ends, which wakes NN, never ME.
        return f["kind"] == "waits" and not names(me, STEPS.split(move)[0]) and not settled(nn)
    if f["kind"] == "asking":
        return mine_alone(me, nn, r)
    if sessions(move) or TITLED.search(move) or SUCCESSOR.search(move):
        return True
    if ON_YOU.match(move):  # in a driven session, "you" is its driver, unless I answer it myself
        return not typed_since(me, nn, since) and (working(nn) or mine_alone(me, nn, r))
    return not MY_DRIVER.search(move)


def unheard(me: str, nn: str, r: dict, f: dict, since: str) -> bool:
    """Whether session NN's finish is none of its launcher ME's: another seat drives it, or its work goes on elsewhere."""
    import successor  # successor imports this
    import ties  # ties imports this
    move = PAGED.sub("", f.get("move") or "")
    if successor.driven(nn) not in ("", me):
        return not names(me, move)
    if f["kind"] == "asking":
        # One launched for me to work with asks me in its own pane, unless its move names ME.
        return ties.with_me(nn, registry.entries()) and not names(me, move)
    if f["kind"] in ("waits", "note") and not (sessions(move) or TITLED.search(move) or SUCCESSOR.search(move)):
        # With nothing of its own still running, its turn's end is its finish, whatever its words.
        return not settled(nn) and not reported(nn, since)
    return aside(me, nn, r, f, since)


# A note saying its session waits, with no Wait for a move.
WAITING = re.compile(r"\bwait(?:s|ing)? (?:on|for)\b", re.I)
# What parts two steps of a move: a sentence's end, or "then".
STEPS = re.compile(r"(?<=[.!?])\s+|,?\s+then\b", re.I)
# A Wait on its own driver, named by role alone.
MY_DRIVER = re.compile(r"\bmy (?:driver|launcher|(?:team(?:['’]s)? )?lead)\b", re.I)


def elsewhere(me: str, nn: str, r: dict, move: str, among: list) -> bool:
    """Whether a Wait of driven session NN ends on a hand that is neither its driver ME's nor one of AMONG's sessions."""
    if names(me, move):
        return False
    named = sessions(move)
    return (any(n not in among for n in named) or not named and bool(TITLED.search(move) or SUCCESSOR.search(move))
            or bool(ON_YOU.match(move)) and mine_to_answer(me, nn, r))


# A Wait on the fresh session taking its own seat.
SUCCESSOR = re.compile(r"\bmy successor\b", re.I)


def teamed(me: str, nn: str) -> bool:
    """Whether session NN, driven by ME, is a team's: its lead, its mission, a mission's helper, or a running drive's."""
    import drive  # each of these reaches this module, so it is named at the first ask
    import launch
    import plans
    return bool(plans.team(nn) or plans.team(me) or launch.teams([nn])) or drive.state(me) == "running"


def taken_back(me: str, nn: str, r: dict, since: str) -> str:
    """When I spoke to lone session NN itself after its driver ME took it and read it last, or "": it is mine again."""
    import typist  # named at the first ask, as this module's other late imports are
    at = typist.spoke(nn, max(since, r.get("taken", "")))
    return at if at and not teamed(me, nn) else ""


def give_back(me: str, nn: str) -> None:
    """Driver ME lets session NN go to me; one it launched, it hears only at its stop from here: launched()'s WITH_ME."""
    import successor  # successor imports this
    successor.release(me, [nn])
    if nn in launches(me):
        update(me, path(me), lambda d: d[nn].update({"on": STOP}) if nn in d else None)


def mine_to_answer(me: str, nn: str, r: dict) -> bool:
    """Whether what driven session NN asks is mine to answer on its own page, never its driver ME's."""
    import drive  # each of these reaches this module, so it is named at the first ask
    import launch
    import plans
    import successor
    import ties
    import typist
    # ME took it to answer that topic, or I ordered its drive: each ask is ME's, always. A take made before
    # `order` was kept reads my words again.
    if r.get("topic") or (r["order"] if "order" in r else successor.i_ordered(me, nn)):
        return False
    if typist.talking(nn, me):
        return True
    # A mission, a pane opened to test or help, a team's lead, and work under a running drive answer to their driver:
    # I may sleep.
    if (r.get("for") in successor.LAUNCHED or plans.team(nn) not in ("", nn) or launch.teams([nn])
            or drive.state(me) == "running"):
        return False
    return ties.with_me(nn, registry.entries())


def mine_alone(me: str, nn: str, r: dict) -> bool:
    """Whether what driven session NN asks is mine to answer, and its driver ME never hears it: a lead lists its team's."""
    return mine_to_answer(me, nn, r) and not teamed(me, nn)


def stop_typed(r: dict, path: str = "") -> bool:
    """Whether the ended session record R names was stopped by a line typed into it, mine or its driver's close."""
    # PATH is its last transcript, when the wait saw it run; else the one its record's id names.
    path = path or next(iter(transcripts.by_id(r.get("session", ""))), "")
    for d in reversed(transcripts.tail(path) if os.path.isfile(path) else []):
        said = str(d.get("content") or "")
        # A stop its hook answered alone leaves this line, and no turn.
        if d.get("type") == "system" and said.startswith(transcripts.HOOK_ANSWERED):
            return "stopped" in said
        if transcripts.opener(d):
            return transcripts.mine(d).startswith("/9-stop")
    return False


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
    path = transcripts.of(registry.entries().get(nn))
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
    """Whether session NN's finish wakes its helper: a newer wave, a move waiting on me or naming it, one acted on, or awaited."""
    return newest_wave(nn) > r.get("wave", 0) or asks(f) or bool(f.get("named") or f.get("acted") or f.get("awaited"))


def helped(mm: str, nn: str, f: dict, since: str) -> dict:
    """Session NN's finish `f` as its helper MM hears it: overtaken, marked "named", "acted" or "awaited", or as it is."""
    f = overtaken(mm, nn, f, since)
    if asks(f):
        return f
    # In a chain of sessions, a finish naming the next one hands it the work.
    if names(mm, f.get("move") or ""):
        return {**f, "named": True}
    if at := sent_me(mm, nn, f):
        # Until I type there, the act still waits on me: MM would only repeat it.
        return {**f, "acted": True} if acted(nn, at) else f
    if not awaits(mm, nn, f, since):
        return f
    # Read as working, it moves no bookmark: its real finish still wakes MM.
    return {**f, "awaited": True} if settled(nn) else finish_working()


def finish_working() -> dict:
    """A finish read as still working."""
    import finish  # finish's own imports reach this module's, so it is named at the first ask
    return finish.found("working")


# A Wait on what the followed session next asks me, never on its work.
ON_ME = re.compile(r"\bnext\b|\bwaits? on (?:you|me)\b", re.I)


def awaits(mm: str, nn: str, f: dict, since: str) -> bool:
    """Whether helper MM waits on the work session NN's turn ended: MM typed into NN since `since`, or Waits on NN's work."""
    path = (registry.entries().get(mm) or {}).get("transcript", "")
    if f["kind"] not in ("waits", "done") or not f["at"]:
        return False
    if typed_since(mm, nn, since):
        return True
    if not os.path.isfile(path):
        return False
    _, at, said = transcripts.last_said(path)
    return (bool(WAITS.match(said)) and names(nn, said) and not ON_ME.search(said)
            and f["at"] > transcripts.stamp(at))


WAITS = re.compile(r"^wait\b", re.I)


def settled(nn: str) -> bool:
    """Whether session NN's turn ended with no run, agent or wait of its own still working, nor a notice of one queued."""
    import wake  # wake's own imports reach this module's, so it is named at the first ask
    rec = registry.entries().get(nn) or {}
    return not wake.waiting(registry.claude_records().get(rec.get("session_id")), rec) and not woken(nn)


# A move handing me an act, which another session may take.
ACTION = re.compile(r"^action\b", re.I)


def sent_me(mm: str, nn: str, f: dict) -> str:
    """When helper MM's last move, an Action naming NN, was written, once NN ended a turn after it; else ""."""
    path = (registry.entries().get(mm) or {}).get("transcript", "")
    if f["kind"] not in ("waits", "asking", "done", "note") or not f["at"] or not os.path.isfile(path):
        return ""
    _, d, said = transcripts.last_said(path)
    at = transcripts.stamp(d)
    return at if ACTION.match(said) and names(nn, said) and f["at"] > at else ""


def acted(nn: str, since: str) -> bool:
    """Whether I acted on session NN since the stamp `since`: typed into it, another session's typing aside."""
    import typist  # named at the first ask, as this module's other late imports are
    path = transcripts.of(registry.entries().get(nn))
    return os.path.isfile(path) and bool(typist.mine_since(nn, path, since))


def overtaken(mm: str, nn: str, f: dict, since: str) -> dict:
    """Session NN's finish `f`, or else the newest turn closed since `since` that waits on me or names helper MM."""
    # A message landing as a turn ends opens the next at once, and `f` reads the newest turn alone.
    import finish  # finish's own imports reach this module's, so it is named at the first ask
    path = (registry.entries().get(nn) or {}).get("transcript", "")
    if (f["kind"] not in ("working", "idle", "waits", "asking", "done", "note") or asks(f) or names(mm, f.get("move") or "")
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


def launched(mm: str, nn: str, with_me: bool = False) -> None:
    """Launcher MM's wait hears session NN from its launch; one I work WITH_ME only at its stop, or a Wait naming MM."""
    entry = {"for": "its finish", "ends": "it stops", "taken": time.strftime(transcripts.STAMP), **identity(nn),
             "bookmark": mark(nn), "on": STOP if with_me else FINISH}
    update(mm, path(mm), lambda d: d.update({nn: entry}))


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
            if wake.queued(seat, got.get("out", ""), got.get("woke", 0)):
                r["read"] = got  # its words wait in line, and open the next turn: told twice, they cost another
                continue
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
