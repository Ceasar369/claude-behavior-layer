#!/usr/bin/env python3
"""stray-wait.py — refuses a wait run in the foreground, or beside anything, in every session.

A PreToolUse hook, matcher Bash, with no skill behind it. A seat hears the
sessions it drives and follows through tools/transcript.py's wait, whose
end starts its next turn: so it runs in the background, alone. A wait
sharing its call, its words sent to /dev/null or cut by a pipe, wakes on a
finish and moves its bookmark, while its seat never reads it: S37, on 30
November, left sessions 20 and 23 waiting on each other. A wait in the
foreground holds the turn until it ends.

A wait is python running transcript.py with the verb wait. A command only
naming it, as a grep, passes. A command the shell cannot read, holding one,
is refused: nothing proves it runs alone.
"""

import json
import os
import re
import shlex
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402

# A wait, as a command line types it.
WAIT = re.compile(r"python3?\s+\S*transcript\.py\s+wait\b")
REFUSAL = ("Refused: the wait runs alone, in the background, so its wake reaches you. Run it as its own call, "
           "nothing beside it, with run_in_background: true and timeout: 7200000, as "
           "`python3 .claude/tools/transcript.py wait --awake`.")


def words(command: str) -> list | None:
    """COMMAND's words as the shell reads them, each `;`, `&&`, `|` or `>`
    a word of its own, or None when it cannot be read."""
    lex = shlex.shlex(command, posix=True, punctuation_chars=True)
    lex.whitespace_split = True
    try:
        return list(lex)
    except ValueError:
        return None


def waits(said: list) -> int:
    """Where a wait starts among SAID's words, its python's place, or -1."""
    return next((i for i in range(len(said) - 2)
                 if os.path.basename(said[i]).startswith("python") and os.path.basename(said[i + 1]) == "transcript.py"
                 and said[i + 2] == "wait"), -1)


def stray(command: str, background: bool) -> bool:
    """Whether COMMAND runs a wait anywhere but alone in the background."""
    said = words(command)
    if said is None:
        return bool(WAIT.search(command))
    at = waits(said)
    if at < 0:
        return False
    alone = at == 0 and "\n" not in command.strip() and not any(set(w) <= set("();<>|&") for w in said)
    return not (alone and background)


def main() -> None:
    try:
        event = json.loads(sys.stdin.read() or "{}")
    except ValueError:
        return
    said = (event.get("tool_input") or {}) if isinstance(event, dict) else {}
    if not isinstance(said, dict) or not isinstance(said.get("command"), str):
        return
    if stray(said["command"], said.get("run_in_background") is True):
        hook.answering = "PreToolUse"
        hook.done(REFUSAL)


if __name__ == "__main__":
    main()
