#!/usr/bin/env python3
"""almanac-publish.py — publishes the almanac once a ship saved one of its files."""

# Red, it still publishes: a stale almanac shows itself, and never holds a code push.

import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import roads  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# What opens a refusal's line.
REFUSED = "The almanac was not published:"
# The almanac's folder, from the project's root.
FOLDER = "code/almanac/"
# The publish, as the almanac's own package names it.
PUBLISH = ["pnpm", "--filter", "almanac", "run", "publish"]
# How its test script starts, and the same run kept, waiting on nothing.
LIMITED, KEPT = "node ../checks/test-limit.ts node ", "node ../checks/test-limit.ts kept node "
# What opens a red's line.
RED = "The almanac is published, but its tests read red:"
# A failed test's line in the runner's output, and a path its failure names.
NOT_OK = re.compile(r"^not ok \d+ - (.+)$")
PATH = re.compile(r"[\w@.-]+(?:/[\w@.-]+)+\.\w+")
# A drawing's own check, code/almanac/test/flows.test.ts's: red, its drawing is out of date, and the redraw mends it.
DRAWING = " fits the format"
# Where a path a failure names is read from: the project's root, then the almanac's flows.
FROM = ("", FOLDER + "flows/")


def tests(run=subprocess.run) -> tuple:
    """How many almanac tests fail, as "N of M" or "", then each failed test with its project files."""
    try:
        with open(os.path.join(ROOT, FOLDER, "package.json")) as f:
            script = json.load(f)["scripts"]["test"]
    except (OSError, ValueError, KeyError):
        return "", []
    r = run(["sh", "-c", script.replace(LIMITED, KEPT, 1)], cwd=os.path.join(ROOT, FOLDER),
            capture_output=True, text=True)
    if r.returncode == 0:
        return "", []
    lines = (r.stdout or "").splitlines()
    # code/checks/test-report.ts ends on "total · 8 tests · 7 pass · 1 fail · 0.2s"; TAP on "# fail 1".
    total = next((x for x in lines if x.startswith("total · ")), "")
    count = lambda word: (m[1] if (m := re.search(rf"(\d+) {word}\b", total)) else
                          next((x.split()[-1] for x in lines if x.startswith(f"# {word} ")), "?"))
    return f"{count('fail')} of {count('tests')} tests", failures(lines)


def failures(lines: list) -> list:
    """Each failed test's name, then the project files its name and failure name, in order."""
    # hooks/8-ship.py reads those files, and tells each one's writer.
    out = []
    for x in lines:
        if found := NOT_OK.match(x):
            out.append((found.group(1), []))
        elif x.startswith(("ok ", "# Subtest: ")):
            out.append(None)
        if out and out[-1]:
            for token in PATH.findall(x):
                path = next((f + token for f in FROM if os.path.isfile(os.path.join(ROOT, f + token))), "")
                if path and path not in out[-1][1]:
                    out[-1][1].append(path)
    return [red for red in out if red]


def said(event: dict, run=subprocess.run) -> str:
    """The line a commit's publish ends on, or "" when it holds no almanac file."""
    if event.get("hook_event_name") != "AfterShip":
        return ""
    if not any(path.startswith(FOLDER) for path in event.get("paths", [])):
        return ""
    failed, reds = tests(run)
    # hooks/8-ship.py types each red named here to its files' writer. A drawing's is counted alone.
    named = "".join(f"\nred · {name}" + "".join(f"\nfile · {path}" for path in files)
                    for name, files in reds if DRAWING not in name)
    r = run(PUBLISH, cwd=ROOT, capture_output=True, text=True)
    lines = [x.strip() for x in f"{r.stdout or ''}\n{r.stderr or ''}".splitlines() if x.strip()]
    if r.returncode != 0:
        refused = next((x for x in lines if x.startswith("Refused")), lines[-1] if lines else "it said nothing.")
        return f"{REFUSED} {refused}{named}"
    published = next((x for x in reversed(lines) if x.startswith("Published")), "")
    if failed:
        return f"{RED} {failed} failed. {published}".strip() + named
    return f"The almanac is published: {published}" if published else "The almanac's publish ended, naming no commit."


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return
    line = said(event)
    if line:
        roads.kept("almanac", event.get("commit", ""), line.startswith((REFUSED, RED)), line.splitlines()[0])
        print(line)


if __name__ == "__main__":
    main()
