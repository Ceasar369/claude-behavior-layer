#!/usr/bin/env python3
"""wake.py — a session waiting on others in the background, and its wake."""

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


# The file a self-armed wait's words go to: its own standard output is a hook's pipe.
TO = ""


def output() -> str:
    """The file this process's words go to: TO, or its standard output's by macOS's F_GETPATH; "" for a pipe."""
    if TO:
        return TO
    try:
        return fcntl.fcntl(1, fcntl.F_GETPATH, bytes(1024)).split(b"\0")[0].decode()
    except (OSError, AttributeError, UnicodeDecodeError):
        return ""


def opened(transcript: str, out: str, after: float) -> bool:
    """Whether a seat read a wake: a tool call naming `out` later than `after`, or the wake's own words reaching it."""
    # A path under /private is named either way, as Claude Code names its own output files.
    # Words sent to a device, like /dev/null, are never read.
    # A self-armed wait's words open with each session and its move, and name `out` from the root: a seat answering
    # from them alone is not told again. Queued and not yet handed over, they reached nobody.
    if not out or out.startswith("/dev/") or not os.path.isfile(transcript):
        return False
    short = os.path.relpath(out, registry.ROOT)
    names, told = {out, out.removeprefix("/private"), short}, f"Read `{short}` whole"
    with open(transcript, errors="ignore") as f:
        for line in f:
            if not any(n in line for n in names):
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            at, message = transcripts.moment(d), d.get("message") or {}
            if not at or at.timestamp() <= after:
                continue
            if d.get("type") == "user" and told in transcripts.texts(message) \
                    or d.get("type") == "attachment" and told in str((d.get("attachment") or {}).get("prompt")):
                return True
            calls = [b for b in message.get("content") or [] if isinstance(b, dict) and b.get("type") == "tool_use"]
            if any(n in json.dumps(b.get("input")) for b in calls for n in names):
                return True
    return False


# One draw asks for the process table once per session it shows. Inside
# once(), this thread asks ps the first time, and every table() after
# reads that same list. So with each reading shared() names.
_held = threading.local()


@contextlib.contextmanager
def once():
    """Every table() inside, on this thread, reads one ps call's list."""
    outer = getattr(_held, "on", False)
    _held.on = True
    try:
        yield
    finally:
        if not outer:
            _held.on, _held.procs, _held.above, _held.shared = False, None, None, None


def shared(name: str, read):
    """What `read` answers; inside once(), read the first time, then handed again, never changed."""
    if not getattr(_held, "on", False):
        return read()
    kept = getattr(_held, "shared", None)
    if kept is None:
        kept = _held.shared = {}
    if name not in kept:
        kept[name] = read()
    return kept[name]


def table() -> list:
    """Every process now, as (pid, parent, command)."""
    if getattr(_held, "on", False):
        if getattr(_held, "procs", None) is None:
            _held.procs = _ps()
        return _held.procs
    return _ps()


def working(pid: int) -> bool:
    """Whether Claude process PID runs a command of its own in the background, never transcript.py's wait."""
    return bool(pid) and any(parent == pid and TOOL in command and "transcript.py wait" not in command
                             for _, parent, command in table())


def armed(pid: int) -> bool:
    """Whether the wait hooks/unwatched.py arms runs under Claude process PID: no transcript names it."""
    return bool(pid) and any(parent == pid and "transcript.py wait" in command and "--rewake" in command
                             for _, parent, command in table())


def _ps() -> list:
    """The process list: inside 1100 read in the background, so a draw starts no program; else one ps call."""
    if ports.PROCESSES.running():
        return [(pid, parent, command) for pid, (parent, _, _, command) in ports.PROCESSES.last().items()]
    return [(pid, parent, command) for pid, (parent, command) in ports.table().items()]


def testing(rec) -> bool:
    """Whether a test of this session's own runs, or waits its turn, now."""
    # No transcript is asked, so a run it never names counts too.
    if getattr(_held, "on", False) and getattr(_held, "above", None) is not None:
        return int(rec.get("pid") or 0) in _held.above
    import page  # page.py loads this module, so it is named here, at the first ask
    tab = page.tool("tests-page")
    what = tab.what
    procs = {pid: (parent, command) for pid, parent, command in table()}
    above = set()
    for parent, command in procs.values():
        if what(command):
            while parent > 1 and parent not in above:
                above.add(parent)
                parent = procs.get(parent, (0, ""))[0]
    # A whole run started detached sits under no session: its folder names
    # its session's process, as the Tests tab reads it.
    for folder in tab.runs():
        pid, named = tab.text(folder, "pid").strip(), tab.text(folder, "session").split()
        if (pid.isdigit() and len(named) == 2 and named[1].isdigit() and not tab.text(folder, "exit").strip()
                and what(procs.get(int(pid), (0, ""))[1])):
            above.add(int(named[1]))
    if getattr(_held, "on", False):
        _held.above = above
    return int(rec.get("pid") or 0) in above


def started(rec) -> datetime.datetime:
    """When a live session's process started, from Claude Code's record."""
    return datetime.datetime.fromtimestamp(rec.get("startedAt", 0) / 1000, datetime.timezone.utc)


def over(rec, mine: dict) -> bool:
    """Whether a live session's turn is over."""
    # Claude Code reads it busy while a background agent runs, so a busy one asks its transcript.
    status = (rec or {}).get("status")
    return status in ("idle", "shell") or (status == "busy" and transcripts.ended(mine.get("transcript", "")))


def waiting(rec, mine: dict) -> bool:
    """Whether a session's turn ended on work still running, asking me nothing."""
    if not rec or not over(rec, mine):
        return False
    path = mine.get("transcript", "")
    if ASKS.match(transcripts.last_said(path)[2]):
        return False
    return bool(transcripts.thread(path).running(started(rec))) or armed(int(rec.get("pid") or 0)) or testing(rec)


def pushing() -> set:
    """Each session whose push's tests run now, by its number and by its Claude pid."""
    # hooks/8-ship.py starts both on their own, so neither is under its process.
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
    """Whether a session's turn ended asking me nothing while its push's tests run."""
    # It moves what a page shows alone: a driver's wait still hears the turn end, by lib/finish.py.
    if not rec or not over(rec, mine) or ASKS.match(transcripts.last_said(mine.get("transcript", ""))[2]):
        return False
    return not pushing().isdisjoint({mine.get("number"), int(rec.get("pid") or 0)})


def launched(rec, mine: dict) -> bool:
    """Whether a session's turn ended asking me to press Launch, and that launch still boots."""
    # A row I never pressed, or one that failed, still waits on me.
    # No row left: each launch claimed its seat, so the session reads idle.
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
