#!/usr/bin/env python3
"""statusline.py — the status line, keeping each account's limits on disk."""

import argparse
import json
import os
import runpy
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))

DRAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "statusline-draw.py")
USAGE = """\
  statusline.py         the limits go where lib/finish.py keeps them
  statusline.py DIR     into DIR instead, for a test

Claude Code hands the status line a payload on stdin after each message. Its
rate_limits hold the account's two windows, five_hour and seven_day, absent
until the session's first answer and just after a resume. This keeps them on
disk, through lib/finish.py, so a capped session's reset can be read from
outside it. It hands the payload on to statusline-draw.py and prints its two
lines, kept too in the session's own folder for its transcript page.

.claude/settings.json runs it through $CLAUDE_PROJECT_DIR: the command runs in
the session's current folder, which a cd moves. It never fails and never
blanks the line."""


def main() -> None:
    if sys.argv[1:2] in (["-h"], ["--help"]):
        argparse.ArgumentParser(description=__doc__, epilog=USAGE,
                                formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    raw = sys.stdin.read()
    # Imported only here, so a library mid-edit by another session skips the limits, never the line.
    try:
        import finish
        import registry
        finish.keep(registry.account(), json.loads(raw).get("rate_limits"), *sys.argv[1:2])
    except Exception:
        pass
    try:
        shown = runpy.run_path(DRAW)["lines"](raw)
        sys.stdout.write(shown)
        keep(json.loads(raw).get("session_id", ""), shown)
    except Exception:
        pass


def keep(session_id: str, lines: str) -> None:
    """The two lines, kept whole in the numbered session's folder for its page."""
    # Written whole, then moved in, so a page never reads half.
    import registry
    number = registry.number_of(session_id)
    if not number or not lines.strip():
        return
    registry.write_whole(os.path.join(registry.folder(number), registry.STATUSLINE), lines)


if __name__ == "__main__":
    main()
