#!/usr/bin/env python3
"""transcript.py — another session's transcript, copied as something I can read.

A transcript is mostly tool traffic. The copy keeps only what was said: my
turns, the session's turns, and one line for each skill it ran and each
file it wrote. Every turn is numbered, so I can point at one. It sits in
the reading session's folder, where 1100 shows it.

A live session is found by its record. An ended one by its title, which
opens with its number. The newest such transcript is the one meant, because
a number is handed out again once its session ends.

  transcript.py copy 11 --into 01            session 11's transcript, into session 01's folder
  transcript.py new 11 [--since T]           its turns after bookmark T, printed
  transcript.py wait 11 --since T            the same, once it has finished
  transcript.py wait 11 12 --since T11 T12   the same for several, once any one has
  transcript.py wait a.md b.md --all         the helpers writing these results files, once every one has finished
  transcript.py wait --awake                 the one wait: all this seat follows and drives

copy prints the copy's path, the session's title, its turns and their span,
its size, then every file in the copied session's folder, one per line. A copy made
again replaces the last one, so it catches up with a session still running.
A session's own copy is transcript-11.md. A copy into another session's
folder is named for its title, transcript-11-docs-skeleton.md, so a later
session on seat 11 never replaces it.

new is how a team lead catches up. It prints only the turns that ended
after T, numbered as the copy numbers them, then a last line: the bookmark
to keep for next time, the newest turn's time to the second. No --since
prints every turn, once. A turn of mine opening "Session NN reports:" is a
helper's report typed into its parent's pane, so it reads as that
session's report, never as mine.

wait runs in the background, its session's turn over, as session-control
runs it. Claude Code starts that session's next turn the moment the wait ends.
A drive's wait adds --awake: the Mac stays awake on power until it ends.

It wakes when a session's transcript or its Claude Code status file is
written, or its process ends, never polled. It returns once one session's
finish is new since its bookmark, as lib/finish.py reads it, or once a
cap's reset or an error's one more try falls due. A driven or followed
session still idle ends it too, at each of lib/wake.py's IDLE after its
last turn. A followed one stops once I write to the waiting seat after
that turn, lib/follow.py's answered(). A driven one idle on the ask its
driver already read never does, lib/follow.py's held(). At its limit, lib/wake.py's, it returns with no finish. Several
sessions take one bookmark each, in their order, so none waits on another.

Its words open with one line naming each session that woke it: by its
finish, or idle. Under it, before any history, one line per session that
woke it says its state and its move, word for word: 31 · asking ·
Answer: session 30, may the helper copy it? One with no move says its
state alone. A wake at its limit has none. Then each session's block: its turns after its bookmark,
its next bookmark, and its state as finish says it, the timeout said
beside it. An idle one says since when, and for how long: idle since
19:25, 12 minutes. One still working prints no turn, and keeps its
bookmark. A finish stamped after the session's last turn moves its
bookmark there, so one finish never wakes it twice.

Each arming and each end puts one line in the waiting session's
wakes.log: the bookmarks it was armed with, then what woke it and every
session's state. A stop, at the Bash tool's limit or by TaskStop, is
logged too. A wait never names its own seat.

--all is for helpers launched together, each named by its results file,
whose first line is "Session NN": its thinker may not know their numbers.
It returns once every one has finished, however each ended its turn, so
its session wakes once. One blocked, gone, full or on an API error ends
it at once: STUCK. A capped one is waited for, and so is one not started.
Its words are each()'s, with no turn.

wait naming no session is the one wait a seat runs, as the follow skill
and session-control arm it: every session it follows, lib/follow.py's
records, and every one it drives, lib/successor.py's, each on the
bookmark its record keeps. A take or a release while it runs joins or
leaves it, heard. One runs per seat: it holds its seat's wakes.log, and a
second is refused at once. Each block's head says what the seat does with
that session. A session stopped, or another on its number, wakes it, and
the wait releases it. A gone one wakes it once, after GRACE. Each next
bookmark is kept as read, with the file the wake's words went to,
lib/wake.py's output(). It moves once the same session arms it again,
having read that file: a tool call of its own naming it, after the wake,
lib/wake.py's opened(). Never read, sent to /dev/null too, the bookmark
stays: the next arm wakes at once on that finish, its line saying "told
before, never read". A wake whose file no path names moves it as before,
and its wakes.log line says so.
A helper's follow, lib/follow.py's wakes(), wakes it only on a turn
that wrote a newer wave, whose move is a Ruling, an Action or an Answer,
one a message overtook too, or ended after the helper's own Action naming
its session: lib/follow.py's helped(). Its other finishes move its bookmark quietly. Its main session
taking a drive wakes it once, and the wait releases it: lib/follow.py's
drives().
A driven session's ask whose move repeats the one its driver last read,
with nothing closed or reported since, adds nothing new: it moves its
bookmark quietly, lib/follow.py's repeats(). A turn that closes a wave,
writes its report, or ends on a stop always wakes its driver. So does
an ask after a session it drives closed, or another took that number,
and one after its driver typed into it: lib/follow.py's replied(). A turn
ending on a Wait, lib/finish.py's waits, wakes it only by naming it,
and then whatever the session left running: lib/told.py. A Wait on the
session's own missions moves its bookmark quietly: lib/follow.py's
aside(). A lead's mission still working at lib/context.py's DRIFT wakes
it once, with its last turn alone: lib/successor.py's drifts().
Its last line: "Wait again.", or "Following and driving nothing."
"""

import argparse
import fcntl
import os
import re
import signal
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import finish  # noqa: E402
import follow  # noqa: E402
import hear  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402
import wake  # noqa: E402
from transcripts import ROOT, STAMP, copy, drawn, find, turns  # noqa: E402


def fresh(title: str, said: list, since: str, then: str = "") -> None:
    """The turns that ended after `since`, then the next bookmark: `then`,
    or else the newest turn's."""
    start = next((i for i, t in enumerate(said) if t[3] > since), len(said))
    # A bookmark compares as text: both are this Mac's clock, to the second.
    print(f"# {title} · {len(said) - start} of {len(said)} turns since "
          f"{since or 'the start'}\n")
    if said[start:]:
        print("\n\n".join(drawn(said[start:], start + 1)) + "\n")
    print(f"Bookmark: {then or (said[-1][3] if said else since)}")


def idle_at(mark: str, after: float = 0) -> float:
    """When a session sitting idle next wakes its watcher: the first of
    wake.IDLE past its last turn, its bookmark, later than `after`. 0 when
    none is left. The named wait passes when it began. The one wait passes
    when its record last woke on this stretch, or 0, so a time that came
    while no wait ran wakes it at once."""
    if not mark:
        return 0
    base = time.mktime(time.strptime(mark, STAMP))
    return next((base + t for t in wake.IDLE if base + t > after), 0)


def idled(ats: dict, got: dict, now: float) -> list:
    """Each session whose idle wake falls due now, still idle."""
    return [n for n, at in ats.items() if at and now >= at and got[n]["kind"] == "idle"]


def wait(numbers: list, marks: dict, limit: int) -> tuple:
    """Each session's finish, once one is new since its bookmark, or once a
    cap's reset or an error's one more try falls due, or at `limit`
    seconds. Also whether no finish ended it, and each session whose idle
    wake fell due, idle_at()'s, which ends it too."""
    got = {}

    def heard() -> bool:
        # Every session is read each time, so every state printed is current.
        for n in numbers:
            got[n] = finish.read(n, marks[n])
        return any(finish.new(got[n], marks[n]) for n in numbers)

    held, live = registry.entries(), registry.claude_records()
    files, pids = [], []
    for n in numbers:
        rec = held.get(n) or {}
        pid = (live.get(rec.get("session_id")) or rec).get("pid")
        files += [rec.get("transcript", "")] + [
            os.path.expanduser(f"{base}/sessions/{pid}.json") for base in registry.LIVE if pid]
        pids += [pid] if pid else []
    heard()
    start = time.time()
    idle_by = {n: idle_at(marks[n], start) for n in numbers}
    while True:
        # An idle session that went back to work, through what its driver
        # typed, ends nothing: the wait runs on to its limit.
        ends = [finish.due(f) for f in got.values() if finish.due(f)] + [start + limit] + [
            at for n, at in idle_by.items() if at > time.time() and got[n]["kind"] == "idle"]
        if hear.until(heard, files, pids, max(0.0, min(ends) - time.time())):
            return got, False, []
        now = time.time()
        idle = idled(idle_by, got, now)
        if idle or now >= start + limit:
            return got, True, idle


def state(f: dict, mark: str) -> str:
    """A finish as finish words it. An idle session adds since when, its
    bookmark, and for how long: idle since 19:25, 12 minutes. A mission at
    context.DRIFT says how full it is: working, 57% of its context."""
    if f["kind"] == "past":
        return f"working, {f['pct']}% of its context"
    if f["kind"] != "idle" or not mark:
        return finish.word(f)
    sat = int(time.time() - time.mktime(time.strptime(mark, STAMP))) // 60
    return f"idle since {mark[11:16]}, {sat} minute{'' if sat == 1 else 's'}"


# The finishes a turn's own move ends: only they carry one.
MOVED = ("done", "asking", "waits")


# Said of a finish a wake already told, whose words its seat never read.
TOLD = "told before, never read"


def woken(names: list, got: dict, marks: dict, told: tuple = ()) -> None:
    """One line per session that woke the wait, before any history: its
    number, its state, and its move word for word, on one line. One woken
    with no move says its state alone: 31 · asking · Answer: may it go?
    One in `told` says TOLD after its state."""
    for n in names:
        move = " ".join((got[n].get("move") or "").split()) if got[n]["kind"] in MOVED else ""
        print(" · ".join([n, state(got[n], marks[n])] + ([TOLD] if n in told else []) + ([move] if move else [])))
    if names:
        print()


# ---- helpers launched together ------------------------------------------------

# A results file's first line: the helper that writes it.
WRITER = re.compile(r"\s*Session (\d{2})\b")

# A finish a helper cannot leave by itself. A capped one can.
STUCK = ("blocked", "gone", "full", "error")


def writer(path: str) -> str:
    """The number of the helper a results file names, or "" when none does yet."""
    try:
        with open(path) as f:
            got = WRITER.match(f.readline())
    except (OSError, UnicodeDecodeError):
        return ""
    return got.group(1) if got else ""


def wait_all(paths: list, marks: dict, limit: int) -> tuple:
    """Each helper's finish, by its results file's path, once every one is
    new since its bookmark, or one is STUCK, or at `limit` seconds. A file
    naming no helper yet reads working: it is not launched, or just was.
    Also each helper's number, and whether the limit ended it."""
    start, got, who = time.time(), {}, {}

    def seen() -> list:
        return [(os.path.isfile(p), writer(p)) for p in paths]

    while True:
        at = seen()
        who.update({p: n for p, (_, n) in zip(paths, at)})

        def heard() -> bool:
            for p in paths:
                got[p] = finish.read(who[p], marks[p]) if who[p] else finish.found("working")
            fresh_now = [f["kind"] for p, f in got.items() if finish.new(f, marks[p])]
            # A file just written, or its first line, is watched from here on.
            return (seen() != at or any(k in STUCK for k in fresh_now)
                    or len(paths) == sum(k != "capped" for k in fresh_now))

        held, live = registry.entries(), registry.claude_records()
        files, pids = [*paths, *{os.path.dirname(os.path.abspath(p)) for p in paths}], []
        for n in filter(None, who.values()):
            rec = held.get(n) or {}
            pid = (live.get(rec.get("session_id")) or rec).get("pid")
            files += [rec.get("transcript", "")] + [
                os.path.expanduser(f"{base}/sessions/{pid}.json") for base in registry.LIVE if pid]
            pids += [pid] if pid else []
        ended = hear.until(heard, files, pids, max(0.0, start + limit - time.time()))
        if seen() != at:
            continue
        return got, who, not ended


def each(got: dict, who: dict, marks: dict) -> None:
    """What a wait for all says: one line per helper, its number, its state
    and its move, then its results file, which holds its work, and its next
    bookmark. No turn is printed."""
    for p, f in got.items():
        move = " ".join((f.get("move") or "").split()) if f["kind"] in MOVED else ""
        mark = max(marks[p], f["at"] or "")
        print(" · ".join([who[p] or "not started", finish.word(f)] + ([move] if move else []) + [p]
                         + ([f"bookmark {mark}"] if mark else [])))


def block(n: str, f: dict, mark: str, late: str) -> None:
    """One session's block: its turns since its bookmark, its next bookmark, its state."""
    path, title = find(n)
    if f["kind"] == "working":
        print(f"# {title or n} · still working\n\nBookmark: {mark}")
    else:
        said = turns(path, n) if path else []
        fresh(title or n, said, mark, max([mark] + [t[3] for t in said[-1:]] + [f["at"] or ""]))
    print(f"State: {state(f, mark)}{late}\n")


# ---- the one wait: everything a seat follows and drives ----------------------

# A seat changing hands reads gone a moment: its successor's claim ends its
# process, then writes the new record. Gone this long, it is told.
GRACE = 30

# Seconds a stopped session's number is given for a new claim's record to
# land, so another session on it is told as such.
CLAIMING = 3


def seat(me: str) -> dict:
    """Every session seat ME follows or drives, by number: (its records
    file, its entry). A drive replaces its follow, so it wins a tie."""
    found = {n: (follow.path(me), r) for n, r in follow.records(follow.path(me)).items()}
    found.update({n: (successor.path(me), r) for n, r in successor.taken(me).items()})
    found.pop(me, None)
    return found


def standing(n: str, kept: dict, held: dict, mark: str) -> dict:
    """Session N's finish as the one wait reads it: finish's, stopped once
    its record went, or reused once another session holds its number."""
    rec = held.get(n)
    if not rec:
        return finish.found("stopped")
    if not follow.same(kept, rec, n):
        return {**finish.found("reused"), "title": rec.get("title", n)}
    return finish.read(n, mark)


def seat_wait(me: str, limit: int) -> tuple:
    """The one wait, as wait() waits, on every session seat ME follows and
    drives, each on its record's bookmark. A take or a release while it
    runs is heard, and joins or leaves it. A session stopped or reused
    wakes it, and a gone one too, once gone GRACE seconds and never told
    before. A session sitting idle wakes it at each of idle_at()'s times,
    at once when one came while no wait ran: its record's idled names the
    bookmark it woke on, and idled_at when. A followed one I answered
    its follower after, follow.answered()'s, wakes it idle no more. Returns (its sessions, their bookmarks, their
    finishes, those that woke it, whether no finish ended it, the idle)."""
    start, gone, logged = time.time(), {}, False
    while True:
        on = seat(me)
        if not on:
            return {}, {}, {}, [], False, []
        marks = {n: r.get("bookmark", "") for n, (_, r) in on.items()}
        # A waves follow never wakes idle: only a new wave wakes it.
        idle_by = {n: 0 if on_waves(f, r) else idle_at(marks[n], r.get("idled_at", 0) if r.get("idled") == marks[n] else 0)
                   for n, (f, r) in on.items()}
        if not logged:
            wake.log(me, "armed · seat · " + " · ".join(f"{n} since {marks[n] or 'the start'}" for n in on)
                     + f" · limit {limit} s")
            logged = True
        got, moved, woke = {}, [], []

        def heard() -> bool:
            moved.clear()
            if seat(me) != on:
                moved.append(me)
                return True
            held, now = registry.entries(), time.time()
            for n, (f, r) in on.items():
                got[n] = standing(n, r, held, marks[n])
                if on_waves(f, r):
                    got[n] = follow.helped(me, n, got[n], marks[n])
                if got[n]["kind"] != "gone":
                    gone.pop(n, None)
                elif n not in gone:
                    gone[n] = now
                    moved.append(n)
            if moved:
                return True
            # A helper's main session driving another wakes it once, to be released.
            for n, (f, r) in on.items():
                if on_waves(f, r) and got[n]["kind"] not in ("stopped", "reused") and (them := follow.drives(n, held)):
                    got[n] = {**finish.found("drives"), "drives": them}
            # A helper's finish that waits on nothing of mine moves its
            # bookmark there, quietly, and the wait goes on: the change is heard.
            # A driven session's ask repeating the one its driver already
            # read, nothing closed or reported since, moves quietly too. So
            # does its Wait naming not its driver, no report written since.
            quiet = {n: (f, got[n]["at"]) for n, (f, r) in on.items()
                     if got[n]["at"] and got[n]["kind"] not in ("gone", "stopped", "reused", "drives")
                     and finish.new(got[n], marks[n])
                     and (on_waves(f, r) and not follow.wakes(n, r, got[n])
                          or f == successor.path(me) and (follow.repeats(me, n, r, got[n])
                                                          or follow.aside(me, n, got[n], marks[n])))}
            if quiet:
                for p in {f for f, _ in quiet.values()}:
                    follow.update(me, p, lambda d, p=p: [d[n].update({"bookmark": at})
                                                         for n, (f, at) in quiet.items() if f == p and n in d])
                wake.log(me, "quiet · " + " · ".join(
                    f"{n} {got[n]['kind']} at {at}, "
                    + ("no new wave, no move on me" if f == follow.path(me)
                       else f"its Wait names not {me}, no report since" if got[n]["kind"] == "waits"
                       else "its ask repeated, nothing closed or reported")
                    for n, (f, at) in quiet.items()))
                moved.append(me)
                return True
            # A lead's working mission at context.DRIFT wakes it, once.
            for n, (f, r) in on.items():
                if got[n]["kind"] == "working" and f == successor.path(me) and (
                        pct := successor.drifts(me, n, r, held)):
                    got[n] = {**finish.found("past"), "pct": pct}
            sid = lambda n: (held.get(n) or {}).get("session_id")
            woke[:] = [n for n, (_, r) in on.items()
                       if got[n]["kind"] in ("stopped", "reused", "drives")
                       or got[n]["kind"] == "gone" and r.get("gone") != sid(n) and now - gone[n] >= GRACE
                       or got[n]["kind"] != "gone" and finish.new(got[n], marks[n])]
            return bool(woke)

        held, live = registry.entries(), registry.claude_records()
        files, pids = [registry.folder(me)], []
        for n in on:
            rec = held.get(n) or {}
            pid = (live.get(rec.get("session_id")) or rec).get("pid")
            files += [rec.get("transcript", ""), registry.folder(n)] + [
                os.path.expanduser(f"{base}/sessions/{pid}.json") for base in registry.LIVE if pid]
            pids += [pid] if pid else []
        if heard():
            if moved:
                continue
            return on, marks, got, woke, False, []
        while True:
            # An idle wake already due, its stretch never woken on, ends it
            # at once: it came while no wait ran.
            now = time.time()
            idle = idled(idle_by, got, now)
            # A followed session idle wakes this seat no more once I wrote
            # here after its last turn: I saw what it waits on.
            # A driven one idle on the ask its driver already read reminds of nothing new.
            quiet = [n for n in idle if on[n][0].endswith(follow.FILE) and follow.answered(me, on[n][1], marks[n])
                     or on[n][0] == successor.path(me) and follow.held(me, n, on[n][1])]
            for n in quiet:
                idle_by[n] = 0
            if quiet:
                wake.log(me, "quiet · " + " · ".join(
                    f"{n} {state(got[n], marks[n])}, "
                    + ("I wrote here after it" if on[n][0].endswith(follow.FILE) else "its ask already read")
                    for n in quiet))
            idle = [n for n in idle if n not in quiet]
            if idle or now >= start + limit:
                return on, marks, got, woke, True, idle
            # A gone session's grace ends once. Told before, it sets no
            # deadline, and no deadline set is ever past.
            ends = [finish.due(f) for f in got.values() if finish.due(f)] + [start + limit] + [
                at + GRACE for at in gone.values() if at + GRACE > now] + [
                at for n, at in idle_by.items() if at > now and got[n]["kind"] == "idle"]
            if hear.until(heard, files, pids, max(0.0, min(ends) - time.time())):
                if moved:
                    break
                return on, marks, got, woke, False, []


def on_waves(file: str, r: dict) -> bool:
    """Whether a record is a follow of its session's new waves alone."""
    return file.endswith(follow.FILE) and r.get("on") == "waves"


def role(file: str, r: dict, n: str = "", f: dict | None = None) -> str:
    """What the seat does with one session, as its block's head says it."""
    if on_waves(file, r):
        if f and f["kind"] == "drives":
            return "you are its second opinion"
        k = follow.newest_wave(n)
        if k > r.get("wave", 0):
            return f"you are its second opinion. Its new wave: wave {k}. Answer it by my-advisor's Step 4"
        if f and f.get("overtaken"):
            return ("you are its second opinion. It asked me this in a turn another turn overtook. "
                    "Check it still waits on me, then my-advisor's Step 5")
        if f and follow.asks(f):
            return "you are its second opinion. Its move waits on me. Advise me on it by my-advisor's Step 5"
        if f and f.get("acted"):
            return ("you are its second opinion. Your Action named it, and it ended a turn since. "
                    "Read whether I did it, by my-advisor's Step 6")
        return "you are its second opinion. Nothing of it waits on me"
    if file.endswith(follow.FILE):
        return (f"you follow it for: {r.get('for') or 'no task named'}. "
                f"It ends when: {r.get('ends') or 'it stops, or I stop it'}")
    return f"you drive it on: {r['topic']}" if r.get("topic") else "you drive it fully"


def seat_block(n: str, file: str, r: dict, f: dict, mark: str, late: str, first: bool) -> str:
    """One session's block in the one wait: its head, its turns since its
    bookmark, its state. A gone one is told whole the `first` time.
    Returns its next bookmark, or "" when it keeps it."""
    # A record keeps the title it took: the number may hold another now.
    head = f"# {r.get('title') or n} · {role(file, r, n, f)}"
    if f["kind"] == "reused":
        print(f"{head}\n\nState: another session holds {n} now, {f['title']}. The wait released it.\n")
        return ""
    if f["kind"] == "stopped":
        print(f"{head}\n\nState: stopped. The wait released it.\n")
        return ""
    if f["kind"] == "drives":
        print(f"{head}\n\nState: it drives {follow.said(f['drives'])}. The wait released it: "
              "wait for my call.\n")
        return ""
    if f["kind"] == "working":
        print(f"{head}\n\nState: working\n")
        return ""
    path = (registry.entries().get(n) or {}).get("transcript", "")
    said = turns(path, n) if os.path.isfile(path) else []
    if f["kind"] == "past":
        # Its last turn alone: the lead reads whether it builds toward its objectives.
        last = [(i, t) for i, t in enumerate(said, 1) if t[0] == f"Session {n}"][-1:]
        print(head + "\n" + "".join("\n" + "\n\n".join(drawn([t], i)) + "\n" for i, t in last)
              + f"\nState: {state(f, mark)}. Team-drive Step 3 says what you do.\n")
        return ""
    start = next((i for i, t in enumerate(said) if t[3] > mark), len(said))
    print(head + "\n")
    if said[start:]:
        print("\n\n".join(drawn(said[start:], start + 1)) + "\n")
    if f["kind"] == "gone":
        print("State: gone. " + ("Its process ended with no stop. It stays yours until it is "
                                 "resumed, handed over or reaped.\n" if first else "As told before.\n"))
    else:
        print(f"State: {state(f, mark)}{late}\n")
    # An overtaken ask moves it no further than itself: what ran on is heard at its own end.
    then = f["at"] if f.get("overtaken") else max([mark] + [t[3] for t in said[-1:]] + [f["at"] or ""])
    return then if then != mark else ""


def seat_main(me: str, sid: str, limit: int) -> None:
    """The one wait, run: one per seat. The seat's wakes.log is held while
    it runs, so a second wait is refused."""
    fd = os.open(os.path.join(registry.folder(me), wake.LOG), os.O_RDWR | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        print(f"A wait already runs for seat {me}. It hears each take and release: arm nothing.")
        return
    try:
        seat_run(me, sid, limit)
    finally:
        os.close(fd)


def seat_run(me: str, sid: str, limit: int) -> None:
    """The one wait, then what woke it, each session's block, and what to
    do next. What the same session read last moves first, once its seat
    read that wake's words. A finish told by a wake never read wakes it
    again at once, said TOLD."""
    unread = {}
    for p in (follow.path(me), successor.path(me)):
        unread.update(follow.armed(me, p, sid))
    if unread:
        wake.log(me, "unread · " + " · ".join(f"{n} told in {out}, never read: told again"
                                              for n, out in unread.items()))
    try:
        on, marks, got, woke, late, idle = seat_wait(me, limit)
    except SystemExit:
        wake.log(me, "stopped, before any finish")
        raise
    if not on:
        print("Following and driving nothing.")
        return
    why = (f"on {', '.join(woke)}" if woke else f"on {', '.join(idle)}, idle" if idle
           else "at its limit, no session finished")
    out, at = wake.output(), time.time()
    print(f"Woke {why}.\n")
    # A new claim empties the folder before it writes its record, so a
    # reused number first reads stopped, for a moment.
    stopped = [n for n in on if got[n]["kind"] == "stopped"]
    if stopped:
        hear.until(lambda: any(n in registry.entries() for n in stopped),
                   [registry.WORK] + [registry.folder(n) for n in stopped], seconds=CLAIMING)
    held, read, seen, gone = registry.entries(), {}, {}, []
    late = ", at the timeout" if late and not woke and not idle else ""
    for n in on:
        if got[n]["kind"] == "stopped" and n in held:
            got[n] = {**finish.found("reused"), "title": held[n].get("title", n)}
    # A finish no later than where an unread wake read to is the one it told.
    told = tuple(n for n in woke if on[n][1].get("told") and got[n]["at"] and got[n]["at"] <= on[n][1]["told"])
    woken(woke or idle, got, marks, told)
    for n, (file, r) in on.items():
        f, first = got[n], got[n]["kind"] == "gone" and n in woke
        then = seat_block(n, file, r, f, marks[n], late, first)
        if f["kind"] in ("stopped", "reused", "drives"):
            (follow.release if file.endswith(follow.FILE) else successor.release)(me, [n])
        elif then:
            read.setdefault(file, {})[n] = then
            if on_waves(file, r):
                seen[n] = {"wave": follow.newest_wave(n)}
            elif file == successor.path(me) and f["kind"] in ("asking", "waits", "done"):
                seen[n] = {"move": follow.move_of(f), "work": follow.work(n)}
            # A gone session moves as before: only its first gone wakes.
            if out and f["kind"] != "gone":
                seen.setdefault(n, {}).update({"out": out, "woke": at})
        if f["kind"] == "past":
            past = {"session": (held.get(n) or {}).get("session_id", ""), "by": sid, "out": out, "woke": at}
            follow.update(me, file, lambda d, n=n, p=past: d.get(n, {}).update({"past": p}))
        if first:
            gone.append((file, n, (held.get(n) or {}).get("session_id", "")))
    for file, marks_read in read.items():
        follow.read(me, file, marks_read, sid, seen)
    for file, n, gone_sid in gone:
        follow.update(me, file, lambda d, n=n, s=gone_sid: d.get(n, {}).update({"gone": s}))
    # Each idle stretch woken on, by its bookmark and when: its next time comes later.
    for n in idle:
        follow.update(me, on[n][0], lambda d, n=n: d.get(n, {}).update({"idled": marks[n], "idled_at": time.time()}))
    print("Wait again." if seat(me) else "Following and driving nothing.")
    sys.stdout.flush()
    wake.log(me, f"woke {why} · " + " · ".join(f"{n} {state(got[n], marks[n])}" + (f", {TOLD}" if n in told else "")
                                               for n in on)
             + (f" · output in {out}" if out else " · output · no path found, read as today"))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("verb", choices=["copy", "new", "wait"])
    ap.add_argument("numbers", nargs="*")
    ap.add_argument("--into", default="")
    ap.add_argument("--since", nargs="*", default=[])
    ap.add_argument("--timeout", type=int, default=wake.LIMIT)
    ap.add_argument("--awake", action="store_true")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    if args.all and (args.verb != "wait" or not args.numbers or any(n.isdigit() for n in args.numbers)):
        sys.exit("--all takes each helper's results file: wait <file> <file> --all.")
    numbers = [] if args.all else [f"{int(n):02d}" for n in args.numbers]

    if args.verb == "wait":
        sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
        me = registry.number_of(sid)
        if not me:
            sys.exit("The wait runs inside a numbered session, the one it wakes.")
        if me in numbers:
            sys.exit(f"Session {me} is this seat. A wait never names its own seat.")
        # A word in a bookmark's place sorts after every time, so its
        # session's turns would never count. It is refused, never waited on.
        wrong = [t for t in args.since if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d", t)]
        if wrong:
            sys.exit(f"Not a bookmark: {' '.join(wrong)}. A bookmark is a time, like 2026-10-02T17:12:13. "
                     "A session with none goes last, with nothing in its place.")
        # A stop sends TERM. It ends the wait, and the log says so.
        signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
        # A drive's wait keeps the Mac awake on power till this process ends, however it ends.
        if args.awake:
            subprocess.Popen(["/usr/bin/caffeinate", "-s", "-w", str(os.getpid())],
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if args.all:
            marks = dict(zip(args.numbers, args.since + [""] * len(args.numbers)))
            wake.log(me, f"armed for all · {' · '.join(args.numbers)} · limit {args.timeout} s")
            try:
                got, who, late = wait_all(args.numbers, marks, args.timeout)
            except SystemExit:
                wake.log(me, "stopped, before every finish")
                raise
            over = [p for p in got if finish.new(got[p], marks[p])]
            why = "at its limit, not all finished" if late else (
                "early, one cannot go on" if any(got[p]["kind"] in STUCK for p in over) else "on every one")
            print(f"Woke {why}.\n")
            each(got, who, marks)
            sys.stdout.flush()
            wake.log(me, f"woke {why} · " + " · ".join(f"{who[p] or p} {finish.word(got[p])}" for p in got))
            return
        if not numbers:
            seat_main(me, sid, args.timeout)
            return
        marks = dict(zip(numbers, args.since + [""] * len(numbers)))
        wake.log(me, "armed · " + " · ".join(f"{n} since {marks[n] or 'the start'}" for n in numbers)
                 + f" · limit {args.timeout} s")
        try:
            got, late, idle = wait(numbers, marks, args.timeout)
        except SystemExit:
            wake.log(me, "stopped, before any finish")
            raise
        woke = [n for n in numbers if finish.new(got[n], marks[n])]
        why = (f"on {', '.join(woke)}" if woke
               else f"on {', '.join(idle)}, idle" if idle
               else "at its limit, no session finished" if late else "with no session named")
        print(f"Woke {why}.\n")
        woken(woke or idle, got, marks)
        for n in numbers:
            block(n, got[n], marks[n], ", at the timeout" if late and not woke and not idle else "")
        sys.stdout.flush()
        wake.log(me, f"woke {why} · " + " · ".join(f"{n} {state(got[n], marks[n])}" for n in numbers))
        return
    if len(numbers) != 1:
        sys.exit(f"{args.verb} takes one session.")
    number = numbers[0]
    since = args.since[0] if args.since else ""

    if args.verb == "new":
        path, title = find(number)
        if not path:
            sys.exit(f"No transcript for session {number}.")
        fresh(title, turns(path, number), since)
        return
    if not args.into:
        sys.exit("copy takes --into, the session folder the copy goes in.")
    into = f"{int(args.into):02d}"
    name = number
    if into != number:
        slug = re.sub(r"[^a-z0-9-]+", "-", (find(number)[1] or number).lower()).strip("-")
        name = slug if slug.startswith(f"{number}-") else f"{number}-{slug}" if slug != number else number
    out = os.path.join(registry.folder(into), f"transcript-{name}.md")
    head = copy(number, out)
    if not head:
        sys.exit(f"No transcript for session {number}.")

    print(os.path.relpath(out, ROOT))
    print(head[0][2:])
    print(head[3])
    print(f"{os.path.getsize(out) // 1024} KB")
    folder = registry.folder(number)
    if os.path.isdir(folder):
        for base, _, names in os.walk(folder):
            for n in sorted(names):
                print(os.path.relpath(os.path.join(base, n), ROOT))


if __name__ == "__main__":
    main()
