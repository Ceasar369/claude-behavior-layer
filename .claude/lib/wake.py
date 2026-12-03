#!/usr/bin/env python3
"""wake.py — a session waiting on others in the background, and its wake.

A driving session runs its wait, tools/transcript.py's, as a background
command, then ends its turn. Claude Code starts its next turn the moment that
command ends, so a finish wakes it, and between finishes my words reach
it at once. A session it drives is named by the number the wait was armed
with, never by a path the wait watches.

Each time the wait is armed, and each time it ends, one line goes into
the waiting session's own folder, wakes.log, flushed at once.

A wake is read once its seat's transcript holds a tool call naming the
file its words went to, after it woke: output() names that file, and
opened() finds the call. Words sent to a device, like /dev/null, are
never read.

A page reads such a session green, as working, while its turn has ended
on work still running and its last move asks me nothing. A wait is that
work, and so is an agent, a command or a browser script it sent to the
background. A server never is. What still runs is read from its
transcript. A test of its own, running or waiting its turn, is that work
too, read from this Mac's processes as the Tests tab reads them:
testing(). So are its push's tests, which run outside it: pushed(). A
turn ended asking me to press Launch reads green only while that launch
boots: launched().

Imported, never run.
"""

import contextlib
import datetime
import fcntl
import json
import os
import re
import threading
import time

import launch
import ports
import registry
import transcripts

# The wait ends itself after 50 minutes, so its session wakes before
# Claude Code's one-hour cache expires. Each wake keeps that cache, and
# Claude Code never compacts the session while it idles. The Bash tool's
# own timeout, 7200000 ms, never cuts it short.
LIMIT = 50 * 60

# A driven or followed session still idle this long after its last turn
# ends the wait, once at each of these seconds: 15 minutes, then an hour.
# The Teams tab shows me what waits on me, so a session never sits idle
# unseen, nor wakes its watcher for good. A followed one stops once I write
# to its follower after its last turn. A driven one idle on the ask its
# driver already read never wakes it: lib/follow.py's held().
IDLE = (15 * 60, 60 * 60)

LOG = "wakes.log"

# Each shell the Bash tool starts opens by sourcing its session's shell
# snapshot, which tells it from the session's other children: its MCP
# servers, its caffeinate.
TOOL = "/shell-snapshots/snapshot-"

# A move asking me something: a ruling, an action or an answer. Any other
# move asks me nothing, a progress note with no move line too.
ASKS = re.compile(r"^(?:ruling|action|answer)\b", re.I)

# A move asking me to press Launch on its session's launch page: launch's own.
PRESS = re.compile(r"^action\b.*\bpress launch\b", re.I)


def log(number: str, line: str) -> None:
    """One line into session NN's wakes.log, on this Mac's clock, flushed at once."""
    with open(os.path.join(registry.folder(number), LOG), "a") as f:
        f.write(f"{time.strftime(transcripts.STAMP)} {line}\n")
        f.flush()


def output() -> str:
    """The file this process's standard output goes to, by macOS's
    F_GETPATH: a background wait's output file, or /dev/null. "" for a
    pipe, or anything else no path names."""
    try:
        return fcntl.fcntl(1, fcntl.F_GETPATH, bytes(1024)).split(b"\0")[0].decode()
    except (OSError, AttributeError, UnicodeDecodeError):
        return ""


def opened(transcript: str, out: str, after: float) -> bool:
    """Whether a seat read a wake: its transcript holds a tool call naming
    `out` later than `after`, in epoch seconds. A path under /private is
    named either way, as Claude Code names its own output files. A device
    is never read."""
    if not out or out.startswith("/dev/") or not os.path.isfile(transcript):
        return False
    names = {out, out.removeprefix("/private")}
    with open(transcript, errors="ignore") as f:
        for line in f:
            if not any(n in line for n in names):
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            at = transcripts.moment(d)
            calls = [b for b in (d.get("message") or {}).get("content") or []
                     if isinstance(b, dict) and b.get("type") == "tool_use"]
            if at and at.timestamp() > after and any(n in json.dumps(b.get("input")) for b in calls for n in names):
                return True
    return False


# One draw asks for the process table once per session it shows. Inside
# once(), this thread asks ps the first time, and every table() after
# reads that same list. So with each reading shared() names.
_held = threading.local()


@contextlib.contextmanager
def once():
    """Every table() inside, on this thread, reads one ps call's list, and
    every reading shared() names is read once."""
    outer = getattr(_held, "on", False)
    _held.on = True
    try:
        yield
    finally:
        if not outer:
            _held.on, _held.procs, _held.above, _held.shared = False, None, None, None


def shared(name: str, read):
    """What `read` answers: inside once(), read the first time this thread
    asks for `name`, and handed again after. Read it, never change it."""
    if not getattr(_held, "on", False):
        return read()
    kept = getattr(_held, "shared", None)
    if kept is None:
        kept = _held.shared = {}
    if name not in kept:
        kept[name] = read()
    return kept[name]


def table() -> list:
    """Every process now, as (pid, parent, command): ports.table()'s one ps
    call, or none inside once() after its first."""
    if getattr(_held, "on", False):
        if getattr(_held, "procs", None) is None:
            _held.procs = _ps()
        return _held.procs
    return _ps()


def working(pid: int) -> bool:
    """Whether Claude process PID runs a command of its own in the
    background: a shell its Bash tool started, never transcript.py's wait.
    A driven Wait's wake, lib/follow.py's aside(), and a still drive's
    bell, lib/standstill.py's, read it."""
    return bool(pid) and any(parent == pid and TOOL in command and "transcript.py wait" not in command
                             for _, parent, command in table())


def _ps() -> list:
    """Inside 1100, the process list read in the background, ports.PROCESSES',
    so a draw starts no program. Anywhere else, one ps call."""
    if ports.PROCESSES.running():
        return [(pid, parent, command) for pid, (parent, _, _, command) in ports.PROCESSES.last().items()]
    return [(pid, parent, command) for pid, (parent, command) in ports.table().items()]


def testing(rec) -> bool:
    """Whether a test of this session's own runs, or waits its turn, now:
    a runner, tools/tests-page.py's what(), under its process. No
    transcript is asked, so a run it never names counts too. Inside
    once(), every runner's processes above it are found once."""
    if getattr(_held, "on", False) and getattr(_held, "above", None) is not None:
        return int(rec.get("pid") or 0) in _held.above
    import page  # page.py loads this module, so it is named here, at the first ask
    what = page.tool("tests-page").what
    procs = {pid: (parent, command) for pid, parent, command in table()}
    above = set()
    for parent, command in procs.values():
        if what(command):
            while parent > 1 and parent not in above:
                above.add(parent)
                parent = procs.get(parent, (0, ""))[0]
    if getattr(_held, "on", False):
        _held.above = above
    return int(rec.get("pid") or 0) in above


def started(rec) -> datetime.datetime:
    """When a live session's process started, from Claude Code's record."""
    return datetime.datetime.fromtimestamp(rec.get("startedAt", 0) / 1000, datetime.timezone.utc)


def over(rec, mine: dict) -> bool:
    """Whether a live session's turn is over. Claude Code reads it busy
    while an agent it sent to the background runs, its turn over or not,
    so a busy one asks its transcript: transcripts.ended's."""
    status = (rec or {}).get("status")
    return status in ("idle", "shell") or (status == "busy" and transcripts.ended(mine.get("transcript", "")))


def waiting(rec, mine: dict) -> bool:
    """Whether a session's turn ended on work still running, asking me nothing.

    `rec` is Claude Code's record for it, `mine` its record in the
    registry. Its turn is over, its last move is no Ruling, Action or
    Answer, and its process still runs work it sent to the background,
    Thread.running's, or a test of its own: testing().
    """
    if not rec or not over(rec, mine):
        return False
    path = mine.get("transcript", "")
    if ASKS.match(transcripts.last_said(path)[2]):
        return False
    return bool(transcripts.thread(path).running(started(rec))) or testing(rec)


def pushing() -> set:
    """Each session whose push's tests run now: by its number, as the watch
    on GitHub's checks names it until they end, and by its Claude pid, as
    the standing of the proof its push started does. hooks/8-ship.py starts
    both on their own, so neither is under its process. Home reads it as a
    look."""
    import page  # page.py loads this module, so it is named here, at the first ask
    tab = page.tool("tests-page")
    procs = table()
    found = {nn for sha, nn in (tab.watch_of(command) for _, _, command in procs)
             if nn and not tab.checks_over(sha, nn)}
    proofs = {pid for pid, _, command in procs if "proof.ts" in command}
    if proofs:
        found |= {pid for s in tab.standings() if not s.get("end") and s.get("pid") in proofs
                  for pid in s.get("above", [])}
    return found


def pushed(rec, mine: dict) -> bool:
    """Whether a session's turn ended asking me nothing while its push's
    tests run: pushing(). It moves what a page shows alone: a driver's wait
    still hears the turn end, by lib/finish.py."""
    if not rec or not over(rec, mine) or ASKS.match(transcripts.last_said(mine.get("transcript", ""))[2]):
        return False
    return not pushing().isdisjoint({mine.get("number"), int(rec.get("pid") or 0)})


def launched(rec, mine: dict) -> bool:
    """Whether a session's turn ended asking me to press Launch, and that
    launch still boots.

    Its turn is over, and its last move asks me to press Launch. Each row
    left on its launch page boots. A row I never pressed, or one that
    failed, still waits on me. No row left: each launch claimed its seat,
    and the session is at a stop, so it reads idle.
    """
    if not rec or not over(rec, mine):
        return False
    said = transcripts.last_said(mine.get("transcript", ""))[2]
    if not PRESS.match(said):
        return False
    number = mine.get("number") or mine.get("title", "")[:2]
    if not number.isdigit():
        return False
    rows = launch.read(number)
    return bool(rows) and all(r.get("status") == "booting" for r in rows)
