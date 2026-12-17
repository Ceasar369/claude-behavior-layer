#!/usr/bin/env python3
"""agenda-copy.py — copies my agenda, .claude/state/agenda/, into agenda-copy/agenda/, which git keeps."""

import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# git ignores .claude/state/, so one wrong delete there would lose every flow's rule. Nothing
# reads the copy: my agenda stays the one home.
AGENDA = os.path.join(ROOT, ".claude", "state", "agenda")
COPY = os.path.join(ROOT, "agenda-copy", "agenda")
SKIPPED = shutil.ignore_patterns(".DS_Store", "__pycache__")  # what .gitignore refuses anyway


def count(folder: str) -> int:
    """How many files `folder` holds, at any depth, what SKIPPED skips aside."""
    return sum(1 for _, _, names in os.walk(folder)
               for name in names if name != ".DS_Store")


def reason(e: Exception) -> str:
    """The first cause of a failed copy, in one line."""
    if isinstance(e, shutil.Error) and e.args and isinstance(e.args[0], list) and e.args[0]:
        src, _, why = e.args[0][0]
        return f"{os.path.basename(src)}: {why}"
    return str(e) or type(e).__name__


def copy(agenda: str, target: str) -> str:
    """Mirrors `agenda` into `target`, and says what it did in one line."""
    if not os.path.isdir(agenda) or not count(agenda):  # an emptied copy is never committed
        state = "empty" if os.path.isdir(agenda) else "missing"
        return f"My agenda's folder is {state}: the ship kept its last copy."
    # Built beside the last one, then swapped in, so a copy failing half way keeps the last.
    fresh, last = target + ".new", target + ".last"
    try:
        for leftover in (fresh, last):
            shutil.rmtree(leftover, ignore_errors=True)
        shutil.copytree(agenda, fresh, ignore=SKIPPED)
        if os.path.isdir(target):
            os.rename(target, last)
        os.rename(fresh, target)
        shutil.rmtree(last, ignore_errors=True)
    except Exception as e:
        shutil.rmtree(fresh, ignore_errors=True)
        if not os.path.isdir(target) and os.path.isdir(last):
            os.rename(last, target)
        return f"My agenda's copy failed, so its last copy stays: {reason(e)}"
    n = count(target)
    return f"My agenda is copied: {n} file{'' if n == 1 else 's'} in agenda-copy/agenda/."


if __name__ == "__main__":
    print(copy(AGENDA, COPY))
    sys.exit(0)  # so the ship commits everything else
