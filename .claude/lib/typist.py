#!/usr/bin/env python3
"""typist.py — who typed a line into a session's pane, when it was not me.

A session's transcript shows every typed line as mine. Two doors type for
a session: tools/panes.py's say, run in a session's shell, whatever loop
or script runs it, and lib/launch.py's first message. Each keeps the line
here as it types it, in path(), one file per reader's number:

  {"at": "2026-12-03T00:00:58", "by": "03", "line": "<digest>"}

`by` is the typer's number, or LAUNCH for a launch no session asked. The
line itself is never kept, its digest is. A line kept counts once, for the
same words reaching the reader at or after `at`: the same words typed
again by me stay mine. Entries older than DAYS go at the next write.

A line I type in a pane, or send from 1100, passes neither door. A page
types through lib/panes.py alone. tools/successor.py's close reads this.

Imported, never run.
"""

import fcntl
import hashlib
import json
import os
import time

import registry
import transcripts

# As long as Claude Code keeps a transcript.
DAYS = 30
LAUNCH = "launch"


def path(nn: str) -> str:
    """The lines kept for session NN."""
    return os.path.join(registry.ROOT, ".claude", "state", "typed", f"{nn}.jsonl")


def digest(line: str) -> str:
    """A line's digest, spacing aside."""
    return hashlib.sha256(" ".join(line.split()).encode()).hexdigest()


def kept(text: str) -> list:
    """Each entry TEXT holds. A line cut short is dropped."""
    out = []
    for raw in text.splitlines():
        try:
            e = json.loads(raw)
        except ValueError:
            continue
        if isinstance(e, dict) and all(isinstance(e.get(k), str) for k in ("at", "by", "line")):
            out.append(e)
    return out


def note(nn: str, line: str, by: str) -> None:
    """Keep that BY types LINE into session NN now, before it is typed, so
    the line never reaches its reader unkept. A file that cannot be
    written never stops the typing: the close then refuses, as for me."""
    old = time.strftime(transcripts.STAMP, time.localtime(time.time() - DAYS * 86400))
    entry = {"at": time.strftime(transcripts.STAMP), "by": by, "line": digest(line)}
    try:
        os.makedirs(os.path.dirname(path(nn)), exist_ok=True)
        with open(path(nn), "a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0)
            held = [e for e in kept(f.read()) if e["at"] >= old] + [entry]
            f.truncate(0)
            f.write("".join(json.dumps(e) + "\n" for e in held))
    except OSError:
        return


def into(nn: str) -> list:
    """Each line kept for session NN, oldest first."""
    try:
        with open(path(nn)) as f:
            fcntl.flock(f, fcntl.LOCK_SH)
            return kept(f.read())
    except OSError:
        return []


def typer(entries: list, line: str, at: str) -> str:
    """Who typed LINE, reaching its reader at the stamp AT, by ENTRIES, or
    "" when nobody kept it: it is mine. The newest entry before AT counts,
    once: it leaves ENTRIES, so its words arriving again are another's."""
    d = digest(line)
    for i in reversed(range(len(entries))):
        if entries[i]["line"] == d and entries[i]["at"] <= at:
            return entries.pop(i)["by"]
    return ""
