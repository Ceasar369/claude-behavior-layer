#!/usr/bin/env python3
"""almanac-answers.py — my co-founder's answers on the almanac branch, listed until a session folds each."""

import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATE = os.path.join(ROOT, ".claude", "state", "almanac", "folded.json")
BRANCH = "almanac"
REF = f"refs/remotes/origin/{BRANCH}"
FOLDER = "answers/"
USAGE = """usage: almanac-answers.py {list | fold <file> <heading>}

  almanac-answers.py list                     each heading not yet folded: its file, heading, first line
  almanac-answers.py fold <file> <heading>    records that heading folded

The answers sit in answers/ on GitHub's almanac branch: one file per
day, answers/YYYY-MM-DD.md, one heading per answer: "## Flow 48 · point
14", "## Flow 48 · opinion", or a walk's, "## Walk 2 · part 3". It is read
after a fetch of origin/almanac, never from a copy that fetch failed to
renew. compliance-check.py lists them beside my co-founder's rulings.

A heading in no shape is listed too, marked unread shape. A session
folds an answer into its flow's almanac file first, then records it here. The record
sits in .claude/state/almanac/folded.json."""
SHAPE = re.compile(r"Flow [\w-]+ · (?:point [\w·-]+|opinion)|Walk \d+ · (?:part [\w-]+|opinion)")


def git(*args: str) -> str:
    """One git call's output, or the run stops naming what git said."""
    run = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=120)
    if run.returncode:
        sys.exit(f"git {args[0]} failed: {run.stderr.strip()[:300]}")
    return run.stdout


def fetch():
    git("fetch", "-q", "origin", f"+refs/heads/{BRANCH}:{REF}")


def headings(text: str) -> list[tuple[str, str]]:
    """Each "## " heading, with the first line of words under it."""
    found, at = [], None
    for line in text.splitlines():
        if line.startswith("## "):
            at = len(found)
            found.append((line[3:].strip(), ""))
        elif at is not None and line.strip() and not found[at][1]:
            found[at] = (found[at][0], line.strip())
    return found


def answers() -> list[tuple[str, str, str]]:
    """Each answer on the fetched branch: its file, its heading, its first line."""
    files = git("ls-tree", "-r", "--name-only", REF, "--", FOLDER).split()
    return [(name, heading, first)
            for name in sorted(files) if name.endswith(".md")
            for heading, first in headings(git("show", f"{REF}:{name}"))]


def folded() -> list[dict]:
    if not os.path.exists(STATE):
        return []
    with open(STATE) as f:
        return json.load(f)


def waiting() -> list[tuple[str, str, str]]:
    """Each answer not yet folded, after a fresh fetch: its file, its heading, its first line."""
    fetch()
    done = {(one["file"], one["heading"]) for one in folded()}
    return [one for one in answers() if one[:2] not in done]


def line(name: str, heading: str, first: str) -> str:
    """One waiting answer, as the list shows it."""
    shape = "" if SHAPE.fullmatch(heading) else " · unread shape"
    return f"{name} · ## {heading}{shape} · {first or '(no words)'}"


def listing(found: list) -> str:
    out = [line(*one) for one in found]
    if not out:
        return "No answer waits."
    return "\n".join([f"Not yet folded: {len(out)}.", *out])


def fold(name: str, heading: str) -> str:
    heading = heading.removeprefix("##").strip()
    fetch()
    if not any(n == name and h == heading for n, h, _ in answers()):
        sys.exit(f"{name} holds no heading \"## {heading}\" on origin/{BRANCH}.")
    kept = folded()
    if not any(one["file"] == name and one["heading"] == heading for one in kept):
        kept.append({"file": name, "heading": heading})
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        with open(STATE, "w") as f:
            json.dump(kept, f, indent=2, ensure_ascii=False)
            f.write("\n")
    return f"Folded: {name} · ## {heading}."


def main(argv: list[str]) -> int:
    if argv == ["list"]:
        found = waiting()
        print(listing(found))
    elif len(argv) == 3 and argv[0] == "fold":
        print(fold(argv[1], argv[2]))
        found = waiting()
    elif argv in (["-h"], ["--help"]):
        print(USAGE)
        return 0
    else:
        print(USAGE)
        return 2
    keep(len(found))
    return 0


def keep(n: int) -> None:
    """How many answers wait, kept for 1100's Almanac mark, which reads red while one does: lib/roads.py."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
    import roads
    roads.keep_answers(n)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
