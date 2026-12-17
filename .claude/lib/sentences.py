#!/usr/bin/env python3
"""sentences.py — how many words a sentence or a title holds, counted one way, and a turn's lines outside fences."""
# The turn's limits live here alone, as CLAUDE.md states them under Communication;
# hooks and tools read them here, so a line passing one passes the other.
# outside() is the one reader skipping fences and copy blocks.
# SEND_TO is talking.md's hand-off shape, "Send to session NN.", its number caught; hooks build their patterns from it.

import re

from items import HEADING, QUOTE, numbers

TITLE_MAX, SENTENCE_MAX, BODY_MAX = 5, 9, 8
# A sentence is held only past SENTENCE_HOLD words, so a slip of one or two
# passes. Its refusal still asks SENTENCE_MAX, the rule a session writes to.
SENTENCE_HOLD = 11
# Every Stop hook's hold ends on this. I never see a held turn, so an answer to a hold
# must stand whole, never pointing at items "above".
UNSEEN = ("I never see a held turn, only the one after it: write your whole answer again, "
        "fixed, then end your turn.")
SEND_TO = r"Send to session (\d{2})"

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


# hooks/shown.py's two readers of a named thing, as talking.md rules: "Each
# number, question, page or coined word it names is restated or defined there."

# A numbered label: "fix 3", "steps 1 to 5". "Member Type 1" is our own name, never one.
NUMBERED = re.compile(r"(?<!member )\b(fix(?:es)?|types?|steps?|options?|points?|missions?)\s+"
                      r"(\d+(?:\s*(?:,\s*|\s+and\s+|\s+to\s+|–|-)\s*\d+)*)\b", re.I)
# A line laying one out: "3 · its title", "**Fix 3: …**", or a numbered list's "3. …".
LAID = re.compile(r"^[\s>*#-]*(?:(?:item|fix|type|step|option|point|mission)\s+)?(\d+)\s*(?:·|:|[.)]\s|—|–)",
                  re.I | re.M)
# What opens a label's own words, right after its number: "fix 3, the login copy".
OWN_WORDS = (",", "·", ":", "(", "—", "–")


def unlaid(text: str, whole: str) -> list:
    """Each numbered label TEXT names, as "fix 3", that WHOLE, the turn, never lays out."""
    shown = {int(m.group(1)) for m in LAID.finditer(whole)}
    out = []
    for line in outside(text):
        line = QUOTE.sub("", CODE.sub("", line))
        for m in NUMBERED.finditer(line):
            if line[m.end():m.end() + 3].lstrip()[:1] in OWN_WORDS:
                continue
            if not set(numbers(m.group(2))) <= shown:
                out.append(m.group(0))
    return list(dict.fromkeys(out))


# Words a session coined that I could not follow, each met in a break: "the
# stash", "the bell", "a card". It grows with each break. "Seat" and "fold"
# stay off: my own skills and tools type both, so every turn naming a seat
# would be held.
COINED = ("stash", "bell", "card", "builder session", "library")
# A card I pay with is plain.
PAID = re.compile(r"\b(?:credit|debit|payment|bank)\s+cards?\b", re.I)


def undefined(text: str, whole: str) -> list:
    """Each coined word TEXT names that WHOLE, the turn, never defines, as "stash is …"."""
    said = "\n".join(QUOTE.sub("", CODE.sub("", PAID.sub("", line))) for line in outside(text))
    whole = PAID.sub("", whole)
    out = []
    for word in COINED:
        named = rf"\b{word}(?:s|es)?"
        if re.search(rf"{named}\b", said, re.I) and not re.search(
                rf"{named}\s*(?:[:(]|\s(?:is|are|means)\b)", whole, re.I):
            out.append(word)
    return out
