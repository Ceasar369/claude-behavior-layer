#!/usr/bin/env python3
"""sentences.py — how many words a sentence or a title holds, counted one way, and a turn's lines outside fences and copy blocks.

hooks/turn-shape.py holds a turn by these counts, and tools/clarify-page.py
refuses an item by them, so a line passing one passes the other.
outside() is the one reader skipping fences and copy blocks, for
hooks/plain.py, hooks/handed.py, hooks/stale-move.py and hooks/turn-shape.py.

Imported, never run.
"""

import re

from items import HEADING

FENCE = re.compile(r"^\s*```")
LABEL = re.compile(r"^\s*\*\*[^*]+\*\*\s*$")
CODE = re.compile(r"`[^`\n]+`")
QUOTE = re.compile(r"\"[^\"\n]*\"|“[^”\n]*”")
HELD = re.compile(r"\x00(\d+)\x00")
MARKER = re.compile(r"^\s*(?:[-*+]\s+(?:\[[ xX]\]\s+)?|\d+[.)]\s+|#{2,6}\s+)")
LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")
SPLIT = re.compile(r"(?<=[.!?])\s+")


def outside(text: str) -> list:
    """Each line outside fences and copy blocks. Their fence and marker lines go too."""
    out, fenced, copy = [], False, False
    for line in text.split("\n"):
        if FENCE.match(line):
            fenced = not fenced
        elif "START COPY" in line or "END COPY" in line:
            copy = "START COPY" in line
        elif not (fenced or copy):
            out.append(line)
    return out


def prose(text: str) -> list:
    """Each line a reader meets as prose: no fence, copy block, table row, quoted line or item title."""
    return [line for line in outside(text) if line.strip() and not re.match(r"^\s*[|>]", line)
            and not LABEL.match(line) and not HEADING.match(line)]


def words(sentence: str) -> int:
    """Its words: a code span, a quote and markup are none."""
    bare = HELD.sub(" ", sentence)
    bare = LINK.sub(r"\1", MARKER.sub("", bare)).replace("*", "")
    return sum(1 for token in bare.split() if re.search(r"\w", token))


def title_words(title: str) -> int:
    """A title's words: a code span is one."""
    return words(CODE.sub("`code`", title))


def sentences(line: str) -> list:
    """The line's sentences, each as (shown words, count)."""
    kept = []

    def hold(m):
        kept.append(m.group(0))
        return f"\x00{len(kept) - 1}\x00"

    held = QUOTE.sub(hold, CODE.sub(hold, line))
    out = []
    for part in SPLIT.split(held.strip()):
        shown = MARKER.sub("", HELD.sub(lambda m: kept[int(m.group(1))], part)).strip()
        out.append((shown, words(part)))
    return out
