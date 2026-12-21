"""covered.py — whether a turn's Ruling asks what my agree, opening that turn, already gave."""
# My agree is a wave I sent, or my yes to the last turn's Ruling. A doubt passes the Ruling: a new choice held
# is a choice I never see.

import os
import re

import transcripts
import waves
import yes

# The share of a list's words that my answers must hold before the list only says them back.
SAID_BACK = 0.6
# Words that carry no act. Numbers, "not" and "never" stay: one of them alone makes a new choice.
EMPTY = set("""a an the i you we me my mine your yours our us it its itself they them their theirs this that these those
    and or but so then now once when while if as at in on to of for from by with into is are was were be been do does did
    will would shall should can could may might must have has had just also only here there all both each
    ruling yes say agree agreed confirm confirmed approve approved accept item items""".split())
AGREE = re.compile(r"^\W*(?:say yes to|agree(?: on| to| with)?|confirm|approve|accept)\b", re.I)
NUMBER = re.compile(r"\d+|one|two|three|four|five|six|seven|eight|nine|ten")
# The items a Ruling names: "items 2 and 3", "items 4 to 6", "item 9".
ITEMS = re.compile(r"\bitems?\s+(\d+(?:(?:\s*,\s*|\s+)(?:and\s+|to\s+)?\d+)*)", re.I)
WORD = re.compile(r"\d+|[a-z]+(?:-[a-z]+)*")


def words(text: str) -> list:
    """The words of TEXT that carry its act, each cut to its stem."""
    found = WORD.findall(re.sub(r"['’](?:s|ll|d|m|re|ve)\b", "", text.lower()))
    return [re.sub(r"(?:ing|ed|es|s|e|(?<=w)n)$", "", w) if len(w) > 3 else w for w in found if w not in EMPTY]


# What a list says around what it lists: how the wave closed, and small words no one act turns on.
AROUND = set(words("wave closed feedback says understand no not nor never up too there where what which any same next out "
                   + "one two three four five six seven eight nine ten"))


def share(text: str, given: str) -> float:
    """How much of TEXT's distinct words GIVEN holds, from 0 to 1."""
    asked = {w for w in words(text) if not w.isdigit()} - AROUND
    return len(asked & set(words(given))) / len(asked) if asked else 0.0


def opened(path: str) -> tuple:
    """The turn under way as (the last turn's words, my message opening it, its records, the last turn's start)."""
    got = transcripts.back(path, lambda records: sum(transcripts.opener(d) for d in records) > 1)
    starts = [i for i, d in enumerate(got) if transcripts.opener(d)]
    if not starts:
        return "", "", [], ""
    at, was = starts[-1], starts[-2] if len(starts) > 1 else 0
    before = [w for d in got[was:at] if d.get("type") == "assistant" and (w := transcripts.words(d.get("message") or {}))]
    return before[-1] if before else "", transcripts.mine(got[at]), got[at + 1:], got[was]


def changed(records: list) -> bool:
    """Whether a file was written, or my next message said no, since my agree: what follows is a new matter."""
    return any(yes.NO.search(transcripts.mine(d)) or d.get("type") == "assistant" and any(
        isinstance(b, dict) and b.get("type") == "tool_use" and transcripts.written(b)
        for b in (d.get("message") or {}).get("content") or []) for d in records)


def wave_of(nn: str, mine: str, agreed: bool, since) -> tuple:
    """The wave MINE answers, as (its head, its answered items); None for both while a newer one waits on me."""
    wave, path, head, items = waves.newest(nn) if nn else (0, "", {}, [])
    if wave and not (head.get("sent") or head.get("closed")):
        return None, None
    began = transcripts.moment(since) if since else None
    # An older wave, answered before the last turn began, says nothing of this message.
    if not wave or began and os.path.getmtime(path) < began.timestamp():
        return {}, []
    typed = " ".join(mine.split()).startswith(waves.then(head).removesuffix("-fold"))
    return (head, [it for it in items if waves.answered(it)]) if typed or agreed else ({}, [])


def covers(asked: str, text: str, nn: str, path: str) -> bool:
    """Whether the Ruling ASKED, ending the turn TEXT of session NN, asks what my agree already gave."""
    before, mine, since, start = opened(path)
    if not mine or changed(since):
        return False
    was = yes.ruling(before)
    agreed = yes.agrees(mine, was)
    head, items = wave_of(nn, mine, agreed, start)
    if head is None or not (agreed or items or head.get("whole")):
        return False
    # An explaining item's Understood rules nothing. Its feedback is still my words.
    ruled = [it for it in items if it.get("agree") == "yes" and it.get("kind") != "explaining"]
    said = [f"{it['title']}\n{it.get('decision', '')}" for it in ruled] + [it.get("feedback", "") for it in items]
    said += [head.get("note", ""), head.get("whole", "")] + ([mine, was] if agreed else [])
    asked = asked.split(":", 1)[-1].strip()
    if AGREE.match(asked):
        first, _, rest = asked.partition(",")
        if named := ITEMS.search(first):
            numbers = [int(n) for n in re.findall(r"\d+", named[1])]
            if re.search(r"\bto\b", named[1]):
                numbers = list(range(numbers[0], numbers[-1] + 1))
            return {str(n) for n in numbers} <= {it["n"] for it in ruled} and not words(ITEMS.sub("", first))
        if not NUMBER.sub("", " ".join(words(AGREE.sub("", first)))).strip():
            body = text.split("**Your move", 1)[0]
            given = "\n".join(said + ([before] if agreed else []))
            return share(body, given) >= SAID_BACK and (not words(rest) or share(rest, given) >= SAID_BACK)
    # One sentence of what I agreed must hold the whole act: words gathered from several make any new choice fit.
    lines = [s for part in said for s in re.split(r"(?<=[.!?])\s+|\n+", part)]
    return bool(words(asked)) and any(set(words(asked)) <= set(words(s)) for s in lines)
