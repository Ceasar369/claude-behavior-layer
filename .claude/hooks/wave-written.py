#!/usr/bin/env python3
"""wave-written.py — a session that wrote a clarify wave since my last message is refused every call but the wave's own."""

# A wave ends the turn that writes it: the session then waits until I answer, never building beside it.
# A read of a wake's file passes, so lib/wake.py's opened() finds it and the next wait never tells it again.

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
    """Whether one call only reads files out of `files`: Read, or a lone cat, head, tail or grep."""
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


def answers(event: dict, number: str) -> bool:
    """Whether one call only types one line into a session this seat drives: panes.py say --to NN --line …"""
    # Outside single quotes, the shell would run what a line only quotes.
    if event["tool_name"] != "Bash" or JOINS.search(re.sub(r"'[^']*'", "", command(event)).replace("\\", "")):
        return False
    import successor
    words = successor.shell_words(command(event)) or []
    words = words[1:] if words[:1] == ["python3"] else words
    return (len(words) == 6 and words[0].endswith(".claude/tools/panes.py") and words[1:3] == ["say", "--to"]
            and words[4] == "--line" and words[3] in successor.taken(number))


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
    if reads(event, told(number)) or answers(event, number):
        return
    hook.answering = "PreToolUse"
    hook.done(f"Refused: wave {wave} is on my page, written this turn. A wave ends the turn that "
              f"writes it. End your turn now, its items in chat, and wait for my answer. Only "
              f"clarify-page.py still runs, transcript.py wait on what you drive, a read of the file its "
              f"wake names, and one line typed alone into a session you drive, panes.py say --to NN --line. "
              f"My next message starts a new turn.")


if __name__ == "__main__":
    main()
