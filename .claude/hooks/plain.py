#!/usr/bin/env python3
"""plain.py — a turn showing me a listed technical word undefined is held once."""

# Anything technical reaches me in plain words, each number restated, as talking.md rules.
# A turn held once ends the second time, so it never loops.

import json
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402
import items  # noqa: E402
import typist  # noqa: E402
from sentences import CODE, UNSEEN, LABEL, outside  # noqa: E402

# A file, its line, and maybe a range: "recipes-rules.ts:1181", "page.py:12-30".
LINED = re.compile(r"\b[\w./-]+\.(?:py|ts|tsx|js|jsx|md|json|swift|sh|css|html|sql|yml|yaml|txt):\d+(?:-\d+)?\b")

# Technical words, each with every form it takes. A word joins only once I ask its meaning.
TECHNICAL = {
    "deploy": r"deploy(?:s|ed|ing|ments?)?",
    "save": r"(?:un)?sav(?:e|es|ed|ing)",
}


def plain_lines(text: str) -> list:
    """The lines a reader meets as prose: no fence, no copy block, no Done, no sources."""
    out, done = [], False
    for line in outside(text):
        if LABEL.match(line):
            done = line.strip().strip("*").strip().lower() == "done"
            continue
        if done or re.match(r"^\s*(\*\*)?sources\b", line, re.I):
            continue
        out.append(line)
    return out


QUOTED = re.compile(r"\"[^\"\n]*\"|“[^”\n]*”")


def faults(text: str) -> tuple:
    lines = plain_lines(text)
    paths = [m.group(0) for line in lines for m in LINED.finditer(line)]
    bare = []
    for line in lines:
        # Words in quotes are quoted, never named: "item 6" talks about the words.
        line = QUOTED.sub("", line)
        for m in items.NAMED.finditer(line):
            after = line[m.end():m.end() + 3].lstrip()
            if after[:1] in (",", "·", ":", "(", "—", "–"):
                continue
            nums = items.numbers(m.group(1))
            if all(items.laid_out(n, text) for n in nums):
                continue
            bare.append(f"item{'s' if len(nums) > 1 else ''} {m.group(1)}")
    return paths, bare, undefined(text)


def undefined(text: str) -> list:
    """Each TECHNICAL word the turn says, in prose, and never defines."""
    said = "\n".join(QUOTED.sub("", CODE.sub("", line)) for line in outside(text)
                     if not re.match(r"^\s*(\*\*)?sources\b", line, re.I))
    out = []
    for word, forms in TECHNICAL.items():
        if re.search(rf"\b{forms}\b", said, re.I) and not re.search(
                rf"\b{forms}\s*(?:[:(]|\s(?:is|are|means)\b)", said, re.I):
            out.append(word)
    return out


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(event, dict):
        sys.exit(0)
    if hook.again(event):
        sys.exit(0)
    # A path's line and a bare item are hooks/shown.py's here, and faults()'s for an outside AI, tools/outside-stop.py.
    words = undefined(event.get("last_assistant_message") or "")
    if words and typist.read(event.get("session_id") or ""):
        print(json.dumps({"decision": "block", "reason": (
            f"Your turn says {', '.join(words)} undefined. Define each in plain words, in this turn: "
            f"\"a {words[0]} is …\", \"{words[0]}: …\", or a bracket. {UNSEEN}")}))


if __name__ == "__main__":
    main()
