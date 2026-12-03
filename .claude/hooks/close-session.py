#!/usr/bin/env python3
"""close-session.py — the hook behind /close-session: this session closes one it drives.

    /close-session 30       this session closes session 30

The close is tools/successor.py's, whole: its report asked for first, its
work kept, its stop typed, its drive let go. Its refusals are its own, and
its lines are said as it printed them. This hook only names the closer,
this session. A hook needs no permission rule, so none approves the
command.
"""

import os
import subprocess
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402
import registry  # noqa: E402

TRIGGER = "/close-session"
TOOL = os.path.join(registry.ROOT, ".claude", "tools", "successor.py")


def target(args: list, mine: str | None) -> str:
    """Why the words close nothing, or "" when they name one session to close."""
    if not mine:
        return "This session holds no number. Run `/0-session-start` first."
    if not args:
        return "Name the session to close. `/close-session 30`."
    if len(args) > 1:
        return "Name one session to close. `/close-session 30`."
    if not args[0].isdigit():
        return f"`{args[0]}` is not a session number."
    if not 1 <= int(args[0]) <= 99:
        return f"`{args[0]}` is not a session number. A number is 01 to 99."
    if f"{int(args[0]):02d}" == mine:
        return f"Session {mine} is this one. `/9-session-stop` closes it."
    return ""


def main() -> None:
    args = hook.words(TRIGGER)
    mine = registry.number_of(args.event.get("session_id") or "")
    if why := target(args, mine):
        hook.done(why)
    r = subprocess.run([sys.executable, TOOL, "close", f"{int(args[0]):02d}", "--by", mine],
                       capture_output=True, text=True)
    said = (r.stdout + r.stderr).strip()
    hook.done(said or f"successor.py close printed nothing, exit {r.returncode}.")


if __name__ == "__main__":
    main()
