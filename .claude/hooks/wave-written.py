#!/usr/bin/env python3
"""wave-written.py — a session that wrote a clarify wave since my last message is refused every call but the wave's own.

A PreToolUse hook, on every tool, with no skill behind it. A wave ends
the turn that writes it: the session then waits until I answer. On 25
November session 94 wrote its wave, ran 5-coder six seconds later, and
built for twenty minutes beside it. My message on something else keeps
the wave open, and its work runs: that message starts a new turn.

    session 04 writes wave 3, then calls Read · refused, told to end its turn
    I type "land it, keep the wave" · its calls run again, the wave still open

Three calls still run after a wave: clarify-page.py, which fixes or
closes it; transcript.py wait, the one wait a seat arms on what it
drives, hooks/unwatched.py's; and a read of what that wait told. A wake's
words sit in a file its seat's own wakes.log names, after "output in".
One cat, head, tail or grep of such files alone, or Read on one, passes.
Its call is what lib/wake.py's opened() finds, so the next wait never
tells that wake again. On 30 November seat 20's wakes were told three
times over, each read refused. Anything joined to the read, another
file, or another seat's wake is refused. A helper's own call passes: a
wave waits until the session's helpers end, as clarify-items rules.

The turn is read from the transcript's tail, lib/transcripts.py's: from
its end back to my last message, a task's notice never one. A wave
written and refused calls write little, so the wave's own call stays in
reach. With no wave open the hook reads no transcript, and no wakes.log.
Any other event, a broken one too, passes in silence.
"""

import json
import os
import re
import shlex
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402
import registry  # noqa: E402
import transcripts  # noqa: E402
import waves  # noqa: E402

# The command that writes a wave.
WRITES = re.compile(r"clarify-page\.py['\"]?\s+wave\b")
# What still runs once the wave is written.
STILL = re.compile(r"clarify-page\.py|transcript\.py['\"]?\s+wait\b")
SHELLS = ("Bash", "Monitor")
# A wake's file, as tools/transcript.py's wait names it in its seat's wakes.log.
TOLD = re.compile(r"· output in (/\S+)$", re.M)
# Anything a shell joins, sends on, or runs inside a command.
JOINS = re.compile(r"[;&|<>$`\\\n\r]")
# Each reader's options, by what they take: none, or the next word.
ALONE = {"cat": re.compile(r"-[benstuv]+"),
         "head": re.compile(r"-\d+|-[nc]\d+"),
         "tail": re.compile(r"-\d+|-[nc]\d+"),
         "grep": re.compile(r"-[cEFHhilnoqsvwx]+|-[ABCm]\d+")}
VALUED = {"cat": (), "head": ("-n", "-c"), "tail": ("-n", "-c"), "grep": ("-e", "-m", "-A", "-B", "-C")}


def command(block: dict) -> str:
    """The shell command one tool call runs, or ""."""
    got = block.get("input") or block.get("tool_input") or {}
    said = got.get("command") if isinstance(got, dict) else ""
    return said if isinstance(said, str) else ""


def written(path: str) -> bool:
    """Whether a wave was written since my last message."""
    for d in reversed(transcripts.tail(path)):
        if d.get("type") in ("user", "attachment") and transcripts.mine(d):
            return False
        if d.get("type") != "assistant":
            continue
        for b in (d.get("message") or {}).get("content") or []:
            if (isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") in SHELLS
                    and WRITES.search(command(b))):
                return True
    return False


def bare(path: str) -> str:
    """A path as either name of it reads: /private/tmp/x and /tmp/x are one."""
    return path.removeprefix("/private")


def told(number: str) -> set:
    """Every file a wake's words went to, as the seat's own wakes.log names it. A device never."""
    try:
        with open(os.path.join(registry.folder(number), "wakes.log"), errors="ignore") as f:
            return {bare(p) for p in TOLD.findall(f.read()) if not p.startswith("/dev/")}
    except OSError:
        return set()


def reads(event: dict, files: set) -> bool:
    """Whether one call only reads files out of `files`: Read on one, or one
    cat, head, tail or grep naming nothing else, joined to nothing."""
    said = event.get("tool_input") if isinstance(event.get("tool_input"), dict) else {}
    if event["tool_name"] == "Read":
        path = said.get("file_path")
        return isinstance(path, str) and bare(path) in files
    line = command(event)
    if event["tool_name"] != "Bash" or JOINS.search(line):
        return False
    try:
        words = shlex.split(line)
    except ValueError:
        return False
    if not words or words[0] not in ALONE:
        return False
    tool, rest = words[0], iter(words[1:])
    pattern, named = tool == "grep", 0
    for w in rest:
        if w in VALUED[tool]:
            pattern = pattern and w != "-e"
            if next(rest, None) is None:
                return False
        elif ALONE[tool].fullmatch(w):
            continue
        elif pattern and not w.startswith("-"):
            pattern = False
        elif bare(w) in files:
            named += 1
        else:
            return False
    return named > 0


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        return
    if not isinstance(event, dict) or event.get("agent_id") or not isinstance(event.get("tool_name"), str):
        return
    if event["tool_name"] in SHELLS and STILL.search(command(event)):
        return
    number = registry.number_of(str(event.get("session_id") or ""))
    if not number:
        return
    wave, head, _ = waves.open_wave(number)
    if not wave or head.get("sent") or not written(str(event.get("transcript_path") or "")):
        return
    if reads(event, told(number)):
        return
    hook.answering = "PreToolUse"
    hook.done(f"Refused: wave {wave} is on my page, written this turn. A wave ends the turn that "
              f"writes it. End your turn now, its items in chat, and wait for my answer. Only "
              f"clarify-page.py still runs, transcript.py wait on what you drive, and a read of "
              f"the file its wake names. My next message starts a new turn.")


if __name__ == "__main__":
    main()
