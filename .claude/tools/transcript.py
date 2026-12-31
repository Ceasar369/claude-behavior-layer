#!/usr/bin/env python3
"""transcript.py — another session's transcript, copied as something I can read."""

HELP = """
The copy keeps only what was said: my turns, the session's turns, and one
line for each skill it ran and each file it wrote, every turn numbered.

A live session is found by its record, an ended one by its title, the
newest first.

  transcript.py copy 11 --into 01            session 11's transcript, into session 01's folder
  transcript.py new 11 [--since T]           its turns after bookmark T, printed
  transcript.py wait 11 --since T            the same, once it has finished
  transcript.py wait 11 12 --since T11 T12   the same for several, once any one has
  transcript.py wait a.md b.md --all         the helpers writing these results files, once every one has finished
  transcript.py wait --awake                 the one wait: all this seat follows and drives
  transcript.py working                      each running session I typed in lately, my newest line

copy prints the copy's path, its title, turns and span, then every file in
the copied session's folder. Made again, it replaces the last one.

new prints only the turns that ended after T, then the bookmark to keep for
next time. No --since prints every turn, once.

wait runs in the background, its session's turn over: Claude Code starts
that session's next turn the moment it ends. --awake keeps the Mac awake.
It returns once one finish is new since its bookmark, as lib/finish.py
reads it, at a cap's reset or an error's next try, at its limit, or at
once when nothing can wake it. Several sessions take one bookmark each, in
their order. Its words open with each session that woke it, its state and
its move, then each one's turns after its bookmark.

--all is for helpers launched together, each named by its results file,
whose first line is "Session NN". It returns once every one has finished,
or at once when one cannot go on: STUCK.

wait naming no session is the one wait a seat runs, as hooks/unwatched.py
arms it at each turn's end, with --rewake: every session it follows, by
lib/follow.py, and drives, by lib/successor.py. A bookmark moves once its
session read the wake: never read, the next arm says "told before, never
read". What wakes a driver, and what moves quietly, is lib/follow.py's.
A lone session I speak to myself wakes its driver once, let go: "yours".
"""

import argparse
import contextlib
import fcntl
import io
import os
import re
import signal
import subprocess
import sys
import threading
import time

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import ais  # noqa: E402
import drive  # noqa: E402
import finish  # noqa: E402
import follow  # noqa: E402
import handover  # noqa: E402
import hear  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402
import ties  # noqa: E402
import transcripts  # noqa: E402
import typist  # noqa: E402
import wake  # noqa: E402
import waves  # noqa: E402
from transcripts import ROOT, STAMP, copy, drawn, find, last_kept, turns  # noqa: E402


def fresh(title: str, said: list, since: str, then: str = "") -> None:
    """The turns that ended after `since`, then the next bookmark: `then`, or else the newest turn's."""
    start = next((i for i, t in enumerate(said) if t[3] > since), len(said))
    # A bookmark compares as text: both are this Mac's clock, to the second.
    print(f"# {title} · {len(said) - start} of {len(said)} turns since "
          f"{since or 'the start'}\n")
    if said[start:]:
        print("\n\n".join(drawn(said[start:], start + 1)) + "\n")
    print(f"Bookmark: {then or (said[-1][3] if said else since)}")


# Seconds a wait nothing can wake reads its sessions again before it ends:
# a line just typed into one starts its turn within them.
SETTLE = 8


def dead(n: str, mark: str) -> dict:
    """Session N's last finish when nothing it can still do wakes a wait bookmarked at MARK, else {}."""
    # Dead: its turn ended on waits or done, no later than MARK, and it runs nothing since. Unsure, the wait runs.
    if finish.read(n, mark)["kind"] != "idle":
        return {}
    last = finish.read(n)
    return last if last["kind"] in ("waits", "done") and last["at"] and last["at"] <= mark else {}


def unwakeable(me: str, numbers: list, marks: dict, same=lambda: True) -> dict:
    """Each session's last finish, once seat ME drives every one and each reads dead, SETTLE seconds on too, else {}."""
    # An idle session is dead to its driver alone, who moves it. One only followed is moved by others, so its wait runs.
    # So is one whose Wait another hand ends, or whose wake still waits in line for ME: neither is its driver's to move.
    driven = successor.taken(me)
    if not numbers or not all(
            n in driven and not driven[n].get("read") and (f := dead(n, marks[n]))
            and not (f["kind"] == "waits" and follow.elsewhere(me, n, driven[n], f["move"], numbers)) for n in numbers):
        return {}
    time.sleep(SETTLE)
    last = {n: dead(n, marks[n]) for n in numbers}
    return last if all(last.values()) and same() else {}


def dead_lines(last: dict) -> str:
    """One line per session of a wait nothing can wake: its state since when, and its move."""
    return "\n".join(f"{n} · {f['kind']} since {f['at'][11:16]} · {' '.join(f['move'].split())}" for n, f in last.items())


def nothing_wakes(me: str, last: dict) -> None:
    """What a wait nothing can wake says, and logs in ME's wakes.log."""
    print("Nothing can wake this wait.\n\n" + dead_lines(last))
    sys.stdout.flush()
    wake.log(me, "nothing can wake this wait · " + dead_lines(last).replace("\n", "; "))


def watched(numbers) -> tuple:
    """Each file whose write can move these sessions' finishes, and their processes."""
    held, live = registry.entries(), registry.claude_records()
    files, pids = [], []
    for n in numbers:
        rec = held.get(n) or {}
        pid = (live.get(rec.get("session_id")) or rec).get("pid")
        files += [rec.get("transcript", ""), registry.folder(n)] + [
            os.path.expanduser(f"{base}/sessions/{pid}.json") for base in registry.LIVE if pid]
        # Another company's AI publishes its state among ais.RUNS, and finishes in its folder: lib/finish.py.
        files += [os.path.join(ais.RUNS, f"{pid}.json")] if pid and rec.get("ai") else []
        pids += [pid] if pid else []
    return files, pids


def wait(numbers: list, marks: dict, limit: int, me: str) -> tuple:
    """Each session's finish once one is new, whether no finish ended it, and each last finish when nothing can wake ME."""
    if last := unwakeable(me, numbers, marks):
        return {}, False, last
    got = {}

    def heard() -> bool:
        # Every session is read each time, so every state printed is current.
        for n in numbers:
            got[n] = finish.read(n, marks[n])
        return any(finish.new(got[n], marks[n]) for n in numbers)

    files, pids = watched(numbers)
    heard()
    start = time.time()
    while True:
        ends = [finish.due(f) for f in got.values() if finish.due(f)] + [start + limit]
        if hear.until(heard, files, pids, max(0.0, min(ends) - time.time())):
            return got, False, {}
        if time.time() >= start + limit:
            return got, True, {}


def state(f: dict, mark: str) -> str:
    """A finish as finish words it, an idle one with its time: "idle since 19:25, 12 minutes"."""
    if f["kind"] != "idle" or not mark:
        return finish.word(f)
    sat = int(time.time() - time.mktime(time.strptime(mark, STAMP))) // 60
    return f"idle since {mark[11:16]}, {sat} minute{'' if sat == 1 else 's'}"


# The finishes a turn's own move ends: only they carry one.
MOVED = ("done", "asking", "waits", "note")
# The finishes a session sits on its open wave by: once read, an ask reads as idle.
SITS = ("asking", "note", "idle")


# Said of a finish a wake already told, whose words its seat never read.
TOLD = "told before, never read"


def woken(names: list, got: dict, marks: dict, told: tuple = ()) -> None:
    """One line per session that woke the wait: its number, state and move, like "31 · asking · Answer: may it go?"."""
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
    """Each helper's finish, by its results file's path, once every one is new or one is STUCK; also their numbers."""
    # A file naming no helper yet reads working: it is not launched, or just was.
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

        files, pids = watched(filter(None, who.values()))
        files += [*paths, *{os.path.dirname(os.path.abspath(p)) for p in paths}]
        ended = hear.until(heard, files, pids, max(0.0, start + limit - time.time()))
        if seen() != at:
            continue
        return got, who, not ended


def each(got: dict, who: dict, marks: dict) -> None:
    """What a wait for all says: one line per helper, with its results file and next bookmark, no turn."""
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
        said = turns(path, n) if path else last_kept(n)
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
    """Every session seat ME follows or drives, by number: (its records file, its entry)."""
    # A paused drive hears nothing: its self-armed wait ends, and its resume's turn arms the next.
    if wake.TO and drive.state(me) == "paused":
        return {}
    # A drive replaces its follow, so it wins a tie.
    found = {n: (follow.path(me), r) for n, r in follow.records(follow.path(me)).items()}
    found.update({n: (successor.path(me), r) for n, r in successor.taken(me).items()})
    found.pop(me, None)
    return found


def standing(n: str, kept: dict, held: dict, mark: str) -> dict:
    """Session N's finish as the one wait reads it: finish's, stopped, or reused."""
    rec = held.get(n)
    if not rec:
        return finish.found("stopped")
    if not follow.same(kept, rec, n):
        return {**finish.found("reused"), "title": rec.get("title", n)}
    # A seat writing its handover's report wakes nobody: its driver asked it.
    if handover.progress(n).get("step") in handover.STEPS:
        return finish.found("working")
    return finish.read(n, mark)


def left_open(me: str, n: str, r: dict) -> dict:
    """The wave session N sits on, an item of it ME's to answer or to list, and unanswered, told once to this session of ME; else {}."""
    items, sid = waves.unvoiced(n, me), (registry.entries().get(me) or {}).get("session_id")
    if not items or follow.mine_alone(me, n, r):
        return {}
    now, told = {"wave": follow.newest_wave(n), "items": items, "by": sid}, r.get("open") or {}
    same = all(told.get(k) == now[k] for k in ("wave", "by")) and set(items) <= set(told.get("items", []))
    return {} if same else now


def heavy(n: str, r: dict, held: dict) -> bool:
    """Whether driven session N is past the handover threshold, and its driver was not told yet."""
    return r.get("heavy") != (held.get(n) or {}).get("session_id") and successor.due(n)[2]


def seat_wait(me: str, limit: int, known: str | None = None) -> tuple:
    """The one wait on every session seat ME follows and drives; returns (sessions, bookmarks, finishes, wakers, ended, last)."""
    # KNOWN, what the last wait nothing could wake told its seat, is never told twice: the wait then runs on.
    # A take or a release while it runs is heard. A session stopped or reused wakes it, and a gone one too, once
    # gone GRACE seconds and never told before. A session sitting idle never wakes it: lib/stall_alarm.py tells
    # its driver. The last finish is read once, after its first read moved what it moves quietly.
    start, gone, logged, checked, paths = time.time(), {}, False, False, {}
    while True:
        on = seat(me)
        if not on:
            return {}, {}, {}, [], False, {}
        # A wake still in line for its seat counts as read: lib/follow.py's armed().
        marks = {n: max(r.get("bookmark", ""), (r.get("read") or {}).get("to", "")) for n, (_, r) in on.items()}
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
                if n in held and follow.same(r, held[n], n):
                    paths[n] = held[n].get("transcript", "")
                got[n] = standing(n, r, held, marks[n])
                if on_waves(f, r):
                    got[n] = follow.helped(me, n, got[n], marks[n])
                # Whatever a lone session I spoke to does next, one voice answers it: mine.
                elif (f == successor.path(me) and got[n]["kind"] not in ("gone", "stopped", "reused")
                      and (at := follow.taken_back(me, n, r, marks[n]))):
                    got[n] = finish.found("yours", at)
                if got[n]["kind"] != "gone":
                    gone.pop(n, None)
                elif n not in gone:
                    gone[n] = now
                    moved.append(n)
            if moved:
                return True
            # One ended by a stop typed into it, mine or its driver's close, is no news: it is let go quietly.
            closed = [n for n, (_, r) in on.items() if got[n]["kind"] in ("stopped", "reused")
                      and follow.stop_typed(r, paths.get(n, ""))]
            if closed:
                let_go(me, closed)
                wake.log(me, "quiet · " + " · ".join(f"{n} {got[n]['kind']}, by a stop typed into it" for n in closed))
                moved.append(me)
                return True
            # A driven session sitting on its wave, an item holding neither my answer nor my verdict,
            # wakes its driver at once, and once.
            asks = [n for n, (f, r) in on.items() if f == successor.path(me)
                    and got[n]["kind"] in SITS and left_open(me, n, r)]
            if asks:
                woke[:] = asks
                return True
            # A helper's finish that waits on nothing of mine moves its
            # bookmark there, quietly, and the wait goes on: the change is heard.
            # A driven session's ask repeating the one its driver already
            # read, nothing closed or reported since, moves quietly too. So
            # does what lib/follow.py's aside() reads as none of its driver's.
            # Past the handover threshold, it wakes its driver all the same, once.
            quiet = {n: (f, got[n]["at"]) for n, (f, r) in on.items()
                     if got[n]["at"] and got[n]["kind"] not in ("gone", "stopped", "reused")
                     and finish.new(got[n], marks[n])
                     and (on_waves(f, r) and not follow.wakes(n, r, got[n])
                          or on_stop(f, r) and not asks_launcher(me, got[n])
                          or on_finish(f, r) and follow.unheard(me, n, r, got[n], marks[n])
                          or f == successor.path(me) and (follow.repeats(me, n, r, got[n])
                                                          or follow.aside(me, n, r, got[n], marks[n]))
                          and not heavy(n, r, held))}
            if quiet:
                for p in {f for f, _ in quiet.values()}:
                    follow.update(me, p, lambda d, p=p: [d[n].update({"bookmark": at})
                                                         for n, (f, at) in quiet.items() if f == p and n in d])
                wake.log(me, "quiet · " + " · ".join(
                    f"{n} {got[n]['kind']} at {at}, "
                    + (f"launched by {me}, no stop, no Wait naming {me}" if on_stop(f, on[n][1])
                       else f"launched by {me}, driven by another seat or its work still going" if on_finish(f, on[n][1])
                       else f"no new wave, no move on me or naming {me}, no work {me} waits on" if f == follow.path(me)
                       else "its ask repeated, nothing closed or reported" if follow.repeats(me, n, on[n][1], got[n])
                       else "its ask is mine to answer, on its own page" if got[n]["kind"] == "asking"
                       else "a note, asking nothing" if got[n]["kind"] == "note"
                       else f"its Wait names not {me} next, no report since")
                    for n, (f, at) in quiet.items()))
                moved.append(me)
                return True
            sid = lambda n: (held.get(n) or {}).get("session_id")
            woke[:] = [n for n, (_, r) in on.items()
                       if got[n]["kind"] in ("stopped", "reused")
                       or got[n]["kind"] == "gone" and r.get("gone") != sid(n) and now - gone[n] >= GRACE
                       or got[n]["kind"] != "gone" and finish.new(got[n], marks[n])]
            return bool(woke)

        files, pids = watched(on)
        files.append(registry.folder(me))
        if heard():
            if moved:
                continue
            return on, marks, got, woke, False, {}
        if not checked:
            checked = True
            last = unwakeable(me, list(on), marks, lambda: seat(me) == on)
            if last and dead_lines(last) != known:
                return on, marks, got, [], False, last
        while True:
            now = time.time()
            if now >= start + limit:
                return on, marks, got, woke, True, {}
            # A gone session's grace ends once. Told before, it sets no
            # deadline, and no deadline set is ever past.
            ends = [finish.due(f) for f in got.values() if finish.due(f)] + [start + limit] + [
                at + GRACE for at in gone.values() if at + GRACE > now]
            if hear.until(heard, files, pids, max(0.0, min(ends) - time.time())):
                if moved:
                    break
                return on, marks, got, woke, False, {}


def on_waves(file: str, r: dict) -> bool:
    """Whether a record is a follow of its session's new waves alone."""
    return file.endswith(follow.FILE) and r.get("on") == "waves"


def on_stop(file: str, r: dict) -> bool:
    """Whether a record is a launch its seat only hears stop."""
    return file.endswith(follow.FILE) and r.get("on") == follow.STOP


def on_finish(file: str, r: dict) -> bool:
    """Whether a record is a launch its seat hears finish, ask and break."""
    return file.endswith(follow.FILE) and r.get("on") == follow.FINISH


def asks_launcher(me: str, f: dict) -> bool:
    """Whether a launched session's finish is a Wait naming its launcher ME."""
    return f["kind"] in ("waits", "done") and follow.names(me, follow.PAGED.sub("", f.get("move") or ""))


def let_go(me: str, numbers: list) -> None:
    """Seat ME lets each ended session go, its drive and its follow alike, so one end is never told twice."""
    follow.release(me, numbers)
    successor.release(me, numbers)


def filed(me: str, r: dict) -> str:
    """The report session R's record names filed in ME's folder since ME launched or took it, or ""."""
    path = os.path.join(drive.report(me, r.get("title") or ""), drive.REPORT)
    try:
        wrote = time.strftime(STAMP, time.localtime(os.path.getmtime(path)))
    except OSError:
        return ""
    return os.path.relpath(path, registry.ROOT) if wrote >= r.get("taken", "") else ""


def role(file: str, r: dict, n: str = "", f: dict | None = None, me: str = "") -> str:
    """What the seat does with one session, as its block's head says it."""
    if on_waves(file, r):
        k = follow.newest_wave(n)
        if k > r.get("wave", 0):
            return (f"you watch its waves. Its new wave: wave {k}. Answer it by your seat's skill: "
                    "thinker-advisor's Step 4, or thinker-second-opinion's Step 3")
        if f and f.get("named"):
            return (f"you follow it for: {r.get('for') or 'no task named'}. Its finish names you: "
                    "your part starts now, on what it finished")
        if f and f.get("overtaken"):
            return ("you are its second opinion. It asked me this in a turn another turn overtook. "
                    "Check it still waits on me, then thinker-advisor's Step 5")
        if f and follow.asks(f):
            return "you are its second opinion. Its move waits on me. Advise me on it by thinker-advisor's Step 5"
        if f and f.get("awaited"):
            return ("you are its second opinion. You wait on its work, or typed into it, and its turn ended. "
                    "Tell me what it did, by thinker-advisor's Step 6")
        if f and f.get("acted"):
            return ("you are its second opinion. Your Action named it, I typed there since, and its turn ended. "
                    "Read whether I did it, by thinker-advisor's Step 6")
        return "you are its second opinion. Nothing of it waits on me"
    if on_stop(file, r):
        if f and f["kind"] in ("waits", "done"):
            return "you launched it. Its Wait names you: your part starts now"
        return "you launched it, and hear its stop"
    if on_finish(file, r):
        if f and f["kind"] == "asking":
            return "you launched it. It asks: answer it from my rulings, or bring it to me"
        if f and f["kind"] in ("done", "waits", "note"):
            return "you launched it. Its turn is over: check its work, then close it, or type what it owes"
        if ties.with_me(n, registry.entries()):
            return "you launched it for me to work with, and hear its finish and its break"
        return "you launched it, and hear its finish, its question and its break"
    if file.endswith(follow.FILE):
        return (f"you follow it for: {r.get('for') or 'no task named'}. "
                f"It ends when: {r.get('ends') or 'it stops, or I stop it'}")
    if r.get("topic"):
        return f"you drive it on: {r['topic']}"
    asks = f and (f["kind"] in SITS or follow.ON_YOU.match(f.get("move") or ""))
    if asks and follow.teamed(me, n) and follow.mine_to_answer(me, n, r):
        return ("you drive it, and I talk with it: I alone answer what it asks me, and its row joins your table, "
                "by team-drive's Step 2")
    return "you drive it fully"


def seat_block(me: str, n: str, file: str, r: dict, f: dict, mark: str, late: str, first: bool) -> str:
    """One session's block in the one wait; returns its next bookmark, or "" when it keeps it."""
    # A gone one is told whole the `first` time.
    # A record keeps the title it took: the number may hold another now.
    head = f"# {r.get('title') or n} · {role(file, r, n, f, me)}"
    if f["kind"] == "reused":
        print(f"{head}\n\nState: another session holds {n} now, {f['title']}. The wait released it.\n")
        return ""
    if f["kind"] == "stopped":
        said = filed(me, r)
        print(f"{head}\n\nState: stopped. " + (f"Its report: `{said}`. " if said else "") + "The wait released it.\n")
        return ""
    if f["kind"] == "yours":
        print(f"{head}\n\nState: I spoke to it myself at {f['at'][11:16]}, so you drive it no more: the wait let it go. "
              f"Tell me so this turn, in one line, with what hands it back: \"Drive session {n}.\"\n")
        return ""
    if f["kind"] == "working":
        print(f"{head}\n\nState: working\n")
        return ""
    path = transcripts.of(registry.entries().get(n))
    said = turns(path, n) if os.path.isfile(path) else []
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


# In its seat's folder: what the last self-armed wait told, and what it said nothing could wake.
WOKE, DEAD = "wake.md", "wake-dead.txt"
# Seconds a self-armed wait may run before it wakes its seat to arm the next: under its hook's timeout in settings.json.
LONGEST = 11 * 3600
# Seconds between two looks at whether the Claude process above still runs.
PULSE = 5


def outlives(parent: int) -> None:
    """Ends this process once its Claude process PARENT is gone: an orphan would hold its seat's one wait."""
    def watch() -> None:
        while os.getppid() == parent:
            time.sleep(PULSE)
        os._exit(0)
    threading.Thread(target=watch, daemon=True).start()


def self_armed(me: str, sid: str, limit: int) -> int:
    """The one wait as hooks/unwatched.py arms it at a turn's end: 2 wakes its seat, stderr its words; 0 says nothing."""
    path, dead = (os.path.join(registry.folder(me), name) for name in (WOKE, DEAD))
    wake.TO, start = path, time.time()
    while True:
        try:
            with open(dead) as f:
                known = f.read()
        except OSError:
            known = None
        said = io.StringIO()
        try:
            with contextlib.redirect_stdout(said):
                seat_main(me, sid, limit, known)
        except Exception as e:  # never silent: an unwatched seat sleeps through every finish
            wake.log(me, f"failed · {type(e).__name__}: {e}")
            print(f"Your wait failed: {type(e).__name__}: {e}. Arm it by hand: `{successor.WAIT}`.", file=sys.stderr)
            return 2 if time.time() - start > PULSE else 1
        text = said.getvalue()
        if not text.startswith(("Woke", "Nothing")):
            return 0
        # At its limit beside sessions nothing can wake, it has nothing new to tell.
        if text.startswith("Woke at its limit") and known and time.time() - start < LONGEST:
            continue
        registry.write_whole(path, text)
        if text.startswith("Nothing"):
            registry.write_whole(dead, text.split("\n\n", 1)[1].strip())
        elif known:
            os.remove(dead)
        print(f"{text.split(chr(10) + '# ', 1)[0].strip()}\n\nRead `{os.path.relpath(path, ROOT)}` whole, then act "
              "by `team-drive` Step 2. I must act, something broke or a work went live → say it. Otherwise handle it, "
              f"and answer one plain line, no title and no move. Something waits on me → that line is its news, then "
              f"Step 2's table, headed `{transcripts.TABLE}`. Nothing does → that line alone, like \"{transcripts.QUIET}\": "
              "my next message asks you for the list. "
              "Your wait arms itself again as your turn ends.", file=sys.stderr)
        return 2


def seat_main(me: str, sid: str, limit: int, known: str | None = None) -> None:
    """The one wait, run: one per seat, its wakes.log held so a second is refused."""
    fd = os.open(os.path.join(registry.folder(me), wake.LOG), os.O_RDWR | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd)
        print(f"A wait already runs for seat {me}. It hears each take and release: arm nothing.")
        return
    try:
        seat_run(me, sid, limit, known)
    finally:
        os.close(fd)


def seat_run(me: str, sid: str, limit: int, known: str | None = None) -> None:
    """The one wait, then what woke it, each session's block, and what to do next."""
    # What the same session read last moves first. A finish told by a wake never read wakes it again at once, said TOLD.
    unread = {}
    for p in (follow.path(me), successor.path(me)):
        unread.update(follow.armed(me, p, sid))
    if unread:
        wake.log(me, "unread · " + " · ".join(f"{n} told in {out}, never read: told again"
                                              for n, out in unread.items()))
    try:
        on, marks, got, woke, late, last = seat_wait(me, limit, known)
    except SystemExit:
        wake.log(me, "stopped, before any finish")
        raise
    if not on:
        print("Following and driving nothing.")
        return
    if last:
        nothing_wakes(me, last)
        return
    why = f"on {', '.join(woke)}" if woke else "at its limit, no session finished"
    out, at = wake.output(), time.time()
    print(f"Woke {why}.\n")
    # A new claim empties the folder before it writes its record, so a
    # reused number first reads stopped, for a moment.
    stopped = [n for n in on if got[n]["kind"] == "stopped"]
    if stopped:
        hear.until(lambda: any(n in registry.entries() for n in stopped),
                   [registry.WORK] + [registry.folder(n) for n in stopped], seconds=CLAIMING)
    held, read, seen, gone = registry.entries(), {}, {}, []
    late = ", at the timeout" if late and not woke else ""
    for n in on:
        if got[n]["kind"] == "stopped" and n in held:
            got[n] = {**finish.found("reused"), "title": held[n].get("title", n)}
    # A finish no later than where an unread wake read to is the one it told.
    told = tuple(n for n in woke if on[n][1].get("told") and got[n]["at"] and got[n]["at"] <= on[n][1]["told"])
    woken(woke, got, marks, told)
    for n, (file, r) in on.items():
        f, first = got[n], got[n]["kind"] == "gone" and n in woke
        then = seat_block(me, n, file, r, f, marks[n], late, first)
        if f["kind"] in ("stopped", "reused"):
            let_go(me, [n])
        elif f["kind"] == "yours":
            follow.give_back(me, n)
        elif then:
            read.setdefault(file, {})[n] = then
            if on_waves(file, r):
                seen[n] = {"wave": follow.newest_wave(n)}
            elif file == successor.path(me) and f["kind"] in ("asking", "waits", "done"):
                seen[n] = {"move": follow.move_of(f), "work": follow.work(n)}
            if file == successor.path(me) and n in woke and heavy(n, r, held):
                follow.update(me, file, lambda d, n=n: d.get(n, {}).update({"heavy": held[n]["session_id"]}))
            # A gone session moves as before: only its first gone wakes.
            if out and f["kind"] != "gone":
                seen.setdefault(n, {}).update({"out": out, "woke": at})
        if file == successor.path(me) and f["kind"] in SITS and (open_now := left_open(me, n, r)):
            follow.update(me, file, lambda d, n=n, o=open_now: d.get(n, {}).update({"open": o}))
        if first:
            gone.append((file, n, (held.get(n) or {}).get("session_id", "")))
    for file, marks_read in read.items():
        follow.read(me, file, marks_read, sid, seen)
    for file, n, gone_sid in gone:
        follow.update(me, file, lambda d, n=n, s=gone_sid: d.get(n, {}).update({"gone": s}))
    print("Wait again." if seat(me) else "Following and driving nothing.")
    sys.stdout.flush()
    wake.log(me, f"woke {why} · " + " · ".join(f"{n} {state(got[n], marks[n])}" + (f", {TOLD}" if n in told else "")
                                               for n in on)
             + (f" · output in {out}" if out else " · output · no path found, read as today"))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, epilog=HELP, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("verb", choices=["copy", "new", "wait", "working"])
    ap.add_argument("numbers", nargs="*")
    ap.add_argument("--into", default="")
    ap.add_argument("--since", nargs="*", default=[])
    ap.add_argument("--timeout", type=int, default=wake.LIMIT)
    ap.add_argument("--awake", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--rewake", action="store_true", help="the one wait as hooks/unwatched.py arms it: exit 2 wakes its seat")
    args = ap.parse_args()
    if args.all and (args.verb != "wait" or not args.numbers or any(n.isdigit() for n in args.numbers)):
        sys.exit("--all takes each helper's results file: wait <file> <file> --all.")
    numbers = [] if args.all else [f"{int(n):02d}" for n in args.numbers]

    if args.verb == "working":
        held = typist.working(registry.number_of(os.environ.get("CLAUDE_CODE_SESSION_ID", "")))
        for nn, title, line in held:
            print(f"Session {nn} · {title} · {' '.join(line.split())[:200]}")
        if not held:
            print("No running session holds a subject with you.")
        return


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
        if args.rewake:
            outlives(os.getppid())
            sys.exit(self_armed(me, sid, args.timeout))
        if not numbers:
            seat_main(me, sid, args.timeout)
            return
        marks = dict(zip(numbers, args.since + [""] * len(numbers)))
        wake.log(me, "armed · " + " · ".join(f"{n} since {marks[n] or 'the start'}" for n in numbers)
                 + f" · limit {args.timeout} s")
        try:
            got, late, last = wait(numbers, marks, args.timeout, me)
        except SystemExit:
            wake.log(me, "stopped, before any finish")
            raise
        if last:
            nothing_wakes(me, last)
            return
        woke = [n for n in numbers if finish.new(got[n], marks[n])]
        why = (f"on {', '.join(woke)}" if woke
               else "at its limit, no session finished" if late else "with no session named")
        print(f"Woke {why}.\n")
        woken(woke, got, marks)
        for n in numbers:
            block(n, got[n], marks[n], ", at the timeout" if late and not woke else "")
        sys.stdout.flush()
        wake.log(me, f"woke {why} · " + " · ".join(f"{n} {state(got[n], marks[n])}" for n in numbers))
        return
    if len(numbers) != 1:
        sys.exit(f"{args.verb} takes one session.")
    number = numbers[0]
    since = args.since[0] if args.since else ""

    if args.verb == "new":
        path, title = find(number)
        said = turns(path, number) if path else last_kept(number)
        if not said and not path:
            sys.exit(f"No transcript for session {number}.")
        fresh(title, said, since)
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
