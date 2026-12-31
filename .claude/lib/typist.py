#!/usr/bin/env python3
"""typist.py — who typed a line into a session's pane, when it was not me."""
# A transcript shows every typed line as mine. Every line typed into a pane passes lib/panes.py's say,
# which keeps it in path(), one file per reader's number: {"at", "by", "line": "<digest>"}.
# An outside AI's first message rides its boot line instead: lib/launch.py's seated() keeps it.
# `by` is the typer's number, LAUNCH for a launch no session asked, or TOOL for a tool typing with no session naming it.
# Only the digest is kept. A kept line counts once, for the same words reaching the reader at or after `at`:
# the same words typed again by me stay mine.
# A line a press of mine types is kept with `by` empty (lib/panes.py's pressed()): mine, yet no sentence I typed there.
# A line I type, in a pane or in 1100's box, or leave in a prompt is kept nowhere.
# A seat's lines go with it; lines before its claim are never read; a file whose session holds no record goes
# at the next line typed anywhere; entries older than DAYS go too.

import fcntl
import hashlib
import json
import os
import re
import sys
import tempfile
import time

import registry
import transcripts

# Minutes a line of mine keeps its session holding my subject.
WITHIN = 30

# As long as Claude Code keeps a transcript.
DAYS = 30
LAUNCH = "launch"
TOOL = "tool"

# The lists every running session reads.
LISTS = os.path.join(registry.ROOT, ".claude", "state", "typed")


def testing() -> bool:
    """Whether this program is a test: a -test.py file, or unittest's own command."""
    main = getattr(sys.modules.get("__main__"), "__file__", None) or ""
    return main.endswith("-test.py") or os.path.basename(os.path.dirname(main)) == "unittest"


def path(nn: str) -> str:
    """The lines kept for session NN."""
    # Beside the records sweep() looks up: a made-up sessions folder never answers for the real lists.
    work = registry.WORK
    folder = os.path.join(os.path.dirname(work) if os.path.basename(work) == "sessions" else work, "typed")
    if folder == LISTS and testing():
        folder = os.path.join(tempfile.gettempdir(), f"typed-{os.getpid()}")
    return os.path.join(folder, f"{nn}.jsonl")


def record(nn: str) -> dict:
    """Session NN's record on disk, {} when it holds none."""
    try:
        with open(os.path.join(registry.folder(nn), registry.RECORD)) as f:
            got = json.load(f)
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def reader(pane: str) -> str:
    """The session whose record names PANE, the newest claim first, or ""."""
    held = []
    try:
        names = os.listdir(registry.WORK)
    except OSError:
        return ""
    for nn in names:
        rec = record(nn) if nn.isdigit() else {}
        if pane and rec.get("pane") == pane:
            held.append((str(rec.get("claimed", "")), nn))
    return max(held)[1] if held else ""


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


def sweep() -> None:
    """Remove each file whose session holds no record: its seat stopped."""
    folder = os.path.dirname(path("00"))
    try:
        names = os.listdir(folder)
    except OSError:
        return
    for name in names:
        nn = name.removesuffix(".jsonl")
        if name.endswith(".jsonl") and not record(nn):
            try:
                os.remove(os.path.join(folder, name))
            except OSError:
                pass


def note(nn: str, line: str, by: str) -> None:
    """Keep that BY types LINE into session NN now, before it is typed."""
    # Kept first, so the line never reaches its reader unkept.
    # A file that cannot be written never stops the typing: the close then refuses, as for me.
    sweep()
    rec = record(nn)
    if not rec:
        return
    old = max(time.strftime(transcripts.STAMP, time.localtime(time.time() - DAYS * 86400)),
              str(rec.get("claimed", "")))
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
    """Each line kept for session NN since its claim, oldest first."""
    since = str(record(nn).get("claimed", ""))
    try:
        with open(path(nn)) as f:
            fcntl.flock(f, fcntl.LOCK_SH)
            return [e for e in kept(f.read()) if e["at"] >= since]
    except OSError:
        return []


def found(entries: list, line: str, at: str) -> dict:
    """The entry ENTRIES keep of LINE, reaching its reader at the stamp AT; {} when nobody kept it."""
    # The newest entry before AT counts once: it leaves ENTRIES, so its words arriving again are another's.
    d = digest(line)
    for i in reversed(range(len(entries))):
        if entries[i]["line"] == d and entries[i]["at"] <= at:
            return entries.pop(i)
    # A successor's first message is kept under the number it booted on, never the seat it takes.
    import launch  # launch's own imports reach this module's, so it is named at the first ask
    return {"by": LAUNCH} if launch.TAKES_SEAT.match(line) else {}


def typer(entries: list, line: str, at: str) -> str:
    """Who typed LINE, reaching its reader at the stamp AT, by ENTRIES; "" when it is mine."""
    return found(entries, line, at).get("by", "")


# A skill's line, as a pane or another company's AI takes it, its words after it.
COMMAND = re.compile(r"(?:/\S+|Run the skill [\w-]+(?:, with these words:|\.?$))\s*")


def sentence(line: str) -> bool:
    """Whether LINE holds words I wrote, never a lone command."""
    got = COMMAND.match(line.strip())
    return not got or len(line.strip()[got.end():].split()) >= 3


def mine_since(nn: str, path: str, since: str) -> list:
    """Each line of mine in session NN's transcript, PATH, since the stamp SINCE, as (clock, line), oldest first."""
    # One another session typed there is not mine.
    kept = into(nn)
    return [(clock, lines[0]) for who, clock, lines, end in transcripts.turns(path, nn)
            if who == "User" and end >= since and lines and not typer(kept, lines[0], end)]


def sentences(nn: str, since: str) -> list:
    """When each sentence I typed into session NN since the stamp SINCE reached it, oldest first: no press, no command."""
    path = transcripts.of(registry.entries().get(nn))
    if not path or not os.path.isfile(path):
        return []
    kept = into(nn)
    return [end for who, _, lines, end in transcripts.turns(path, nn)
            if who == "User" and end >= since and lines and not found(kept, lines[0], end) and sentence(lines[0])]


# My pick, as a prototype page's Send types it: g2/v1, its looks, its note.
PICK = re.compile(r"g\d+/v\d+\b")


def spoke(nn: str, since: str) -> str:
    """When I last typed a sentence into session NN after the stamp SINCE, or sent my pick of a look there, or ""."""
    path = transcripts.of(registry.entries().get(nn))
    if not path or not os.path.isfile(path):
        return ""
    kept, last = into(nn), ""
    for who, _, lines, end in transcripts.turns(path, nn):
        if who != "User" or end <= since or not lines:
            continue
        # A press is kept with no typer: mine, and my pick alone speaks to the session.
        by = found(kept, lines[0], end)
        if PICK.match(lines[0]) and not by.get("by") or not by and sentence(lines[0]):
            last = end
    return last


def talking(nn: str, driver: str) -> bool:
    """Whether I talk with session NN: sentences() there within WITHIN minutes, and seat DRIVER typed nothing since."""
    mine = sentences(nn, time.strftime(transcripts.STAMP, time.localtime(time.time() - WITHIN * 60)))
    return bool(mine) and not any(e["at"] > mine[-1] for e in into(nn) if e["by"] == driver)


def read(session_id: str) -> bool:
    """Whether I read this session's turns: nobody drives it in full, or I typed there myself."""
    # A seat's mission, writer or helper is read by its driver alone. Unsure, I read it.
    import successor  # successor's own imports reach this module's, so it is named at the first ask
    try:
        held = registry.entries()
        nn = registry.number_of(session_id, held)
        if not nn or nn in successor.topics(held) or not successor.driven(nn, held):
            return True
        return bool(mine_since(nn, transcripts.of(held[nn]), str(held[nn].get("claimed", ""))))
    except (OSError, ValueError, KeyError):
        return True


def working(me: str, now: float | None = None) -> list:
    """Each running session but ME holding a line of mine from the last WITHIN minutes, as (number, title, line)."""
    since = time.strftime(transcripts.STAMP, time.localtime((now or time.time()) - WITHIN * 60))
    live, out = registry.claude_records(), []
    for nn, rec in sorted(registry.entries().items()):
        if nn == me or rec.get("session_id") not in live:
            continue
        path = transcripts.of(rec)
        if not path or not os.path.isfile(path):
            continue
        said = mine_since(nn, path, since)
        if said:
            out.append((nn, rec.get("title", nn), said[-1][1]))
    return out
