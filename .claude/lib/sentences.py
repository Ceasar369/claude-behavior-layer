#!/usr/bin/env python3
"""sentences.py — how many words a sentence or a title holds, counted one way, and a turn's lines outside fences."""
# The turn's limits live here alone, as CLAUDE.md states them under Communication;
# hooks and tools read them here, so a line passing one passes the other.
# outside() is the one reader skipping fences and copy blocks.
# SEND_TO is talking.md's hand-off shape, "Send to session NN.", its number caught; hooks build their patterns from it.

import re

from items import HEADING, QUOTE

TITLE_MAX, SENTENCE_MAX, BODY_MAX = 5, 9, 8
# An item's sentence is held only past SENTENCE_HOLD words: rewriting reads its whole conversation again.
# A turn's sentence past TURN_HOLD words, and its body past BODY_MAX sentences, leave a lesson; a body
# past BODY_HOLD is still held.
SENTENCE_HOLD = 11
TURN_HOLD = 14
BODY_HOLD = 16
# Every Stop hook's hold ends on this. I never see a held turn, so an answer to a hold
# must stand whole, never pointing at items "above".
UNSEEN = ("I never see a held turn, only the one after it: write your whole answer again, "
        "fixed, then end your turn.")
SEND_TO = r"Send to session (\d{2})"
# talking.md's five hand-off shapes, each as it opens its line, its closing full stop left to the reader.
HANDOFF_SHAPE = (rf"(?:{SEND_TO}|" r"Send my verdicts on session \d{2}['’]s page|"
                 r"Type `[^`\n]+`(?: here| in session \d{2})?|Paste `[^`\n]+` into [^\n]+?)")

FENCE = re.compile(r"^\s*```")
LABEL = re.compile(r"^\s*\*\*[^*]+\*\*\s*$")
CODE = re.compile(r"`[^`\n]+`")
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


# talking.md's "Every word earns its place": the filler words I ruled.
FILLER = re.compile(r"\b(?:actually|currently|simply)\b", re.I)


def fillers(text: str) -> list:
    """Each filler word the turn's prose holds, once each, lowercased. A code span or quote holds none."""
    found = [w.lower() for line in prose(text) for w in FILLER.findall(QUOTE.sub("", CODE.sub("", line)))]
    return list(dict.fromkeys(found))


def buttoned(line: str) -> bool:
    """Whether a line I sent is one my page's buttons type, never words I wrote."""
    line = (line or "").strip()
    if line.startswith("/"):
        return True
    import drive  # read only for a line no slash opens
    return line in (drive.PAUSE, drive.RESUME)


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
