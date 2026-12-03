#!/usr/bin/env python3
"""objectives.py — marks each objective of my mission that waits on my lock-in, from my lock-in line.

A mission's objectives sit beside it, as lib/missions.py finds them: a
team's in its lead's folder, missions/<id>-objectives.md, an extra
mission's beside its file. An objective is a `- [ ]` line, then its
indented `Run:` or `Yours:` line. One whose `Yours:` names my lock-in,
`Yours: my lock-in, in this session's prototype rounds on 1100`, waits on
the line the prototype page's Send types: g1/v1 — I lock it in; this is my
lock-in. That line is my judgment already, so no clarify wave asks it
again. Each such objective turns `- [x]`, with a `Shown:` line quoting it.
team-check finds the same line in the session's transcript.

A line that is no lock-in marks nothing. An objective already marked
stays as it is, so a second run changes nothing.

  objectives.py lock-in NN "<my line>"
"""

import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import missions  # noqa: E402
import registry  # noqa: E402
from prototypes import LOCK_IN  # noqa: E402

# My lock-in line: a variation, its looks each picked, then the words.
LINE = re.compile(r"g\d+/v\d+(?: · [A-Za-z0-9]+: look \d+(?:\.\d+)?)* — " + re.escape(LOCK_IN))


def marked(text: str, line: str) -> tuple:
    """TEXT with each open objective waiting on my lock-in marked by LINE,
    and the first line of each one marked."""
    rows, done = text.split("\n"), []
    for i, mark, under in reversed(missions.objectives(rows)):
        if mark == "x" or any(r.strip().startswith("Shown:") for r in under) or not missions.waits(under):
            continue
        rows[i + len(under)] += f'\n  Shown: my lock-in, typed by Send on 1100: "{line}"'
        done.insert(0, rows[i][6:])
        rows[i] = "- [x] " + rows[i][6:]
    return "\n".join(rows), done


def lock_in(nn: str, line: str) -> str:
    """Mark my mission's objectives waiting on my lock-in. What it marked, in lines."""
    if not LINE.fullmatch(line.strip()):
        return "That line is no lock-in. Nothing was marked."
    k, path = missions.found(nn)
    if not k:
        return f"Session {nn} runs no mission. Nothing was marked."
    try:
        with open(path) as f:
            text = f.read()
    except OSError:
        return f"Mission {k} has no objectives file. Nothing was marked."
    text, done = marked(text, line.strip())
    if not done:
        return f"No objective of {k} waits on my lock-in."
    registry.write_whole(path, text)
    return "\n".join(f"Marked, in {path}: {d}" for d in done)


def main() -> None:
    if len(sys.argv) != 4 or sys.argv[1] != "lock-in" or not re.fullmatch(r"\d{2}", sys.argv[2]):
        sys.exit(__doc__.strip().split("\n")[-1].strip())
    print(lock_in(sys.argv[2], sys.argv[3]))


if __name__ == "__main__":
    main()
