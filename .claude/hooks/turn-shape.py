#!/usr/bin/env python3
"""turn-shape.py — a turn with a long sentence, title or body, a title naming an item, a late Your move, a hand-off inside a copy block, an unchanged Running, a move's pronoun naming nothing or a filler word is held once."""

# A sentence holds only past SENTENCE_HOLD, so a slip of a word or two passes, and still asks nine.
# The hold names each sentence it counted, so one retry is enough; held once, a turn ends the second time.

import json
import os
import re
import sys
import time

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(CLAUDE, "lib"))
import hook  # noqa: E402
import transcripts  # noqa: E402
import turn_lessons  # noqa: E402
import typist  # noqa: E402
from items import HEADING  # noqa: E402
from sentences import (BODY_MAX, FENCE, UNSEEN, LABEL, SEND_TO, SENTENCE_HOLD, SENTENCE_MAX, TITLE_MAX,  # noqa: E402
                       fillers, outside, prose, sentences, title_words)
from transcripts import MOVE  # noqa: E402

WHY = ("Why: I read every turn at a glance, between sessions. "
       "A long line makes me stop and read it twice.")
REDO = ("Change the wording only. Redo no work, and run no tool. "
        "Cut words. Never split a sentence into more.")
# A long body may move into one of the skills it names: the only tool it runs.
MOVE_IT = ("Redo no work. Cut the body, or run the one skill named. "
           "Cut words. Never split a sentence into more.")

TITLE = re.compile(r"^#\s+(.+?)\s*#*\s*$")
# A title naming an item, or ending on a verdict, never its subject:
# talking.md's "Name the subject, never the category". From 22 to 26
# November seven turns titled so were misread, "Item 17: agree" among them.
ITEM_TITLE = re.compile(r"^items?\s+\d+|\b(?:agree|agreed|feedback|take)[.!]?$", re.I)
# A copy block right under this line holds words another session reads.
# I read them first, so its sentences count as the body's do.
SEND = re.compile(rf"^{SEND_TO}\.$")
# A line in one of talking.md's five hand-off shapes, whole.
HANDOFF = re.compile(rf"^(?:{SEND_TO}\.|" r"Send my verdicts on session \d{2}['’]s page\.|"
                     r"Type `[^`\n]+`(?: here| in session \d{2})?\.|Paste `[^`\n]+` into [^\n]+\.)$")


# Where the body ends: Done, Running, Your move, or a wave's first item.
BODY_ENDS = re.compile(r"^\s*\*\*(?:Done|Running)[.:]?\*\*\s*$", re.I)
LONG = ("Your body has {n} sentences. CLAUDE.md allows {max}. An explanation goes into the skill "
        "clarify-items, one idea per item: chat keeps each item's title. Several rulings go there too. "
        "A side subject is cut, never parked. Anything else, cut.")


# A step of clarify-steps' list: its number, then its owner in bold.
STEP = re.compile(r"^\s*\d+\.\s+\*\*(?:You|Me|Session \d{2}|New session)\*\*")


def body(text: str) -> int:
    """The body's sentences: every prose line after the title, before Done, Running, Your move or an item."""
    # A step, with the indented lines under it, counts none: a list of steps keeps its full length.
    lines, step = [], False
    for line in outside(text):
        if MOVE.match(line) or BODY_ENDS.match(line) or HEADING.match(line):
            break
        step = bool(STEP.match(line)) or step and line[:1] in (" ", "\t", "")
        if not step:
            lines.append(line)
    return sum(len(sentences(line)) for line in prose("\n".join(lines)) if not TITLE.match(line))


RUNNING = re.compile(r"^\s*\*\*Running[.:]?\*\*\s*$", re.I)
SAME = "Your Running section repeats your last turn's, word for word. Running shows only what changed: drop it."


def running(text: str) -> str:
    """The Running section's lines, word for word, or "" when the turn holds none."""
    out, at = [], False
    for line in outside(text):
        if not at:
            at = bool(RUNNING.match(line))
        elif LABEL.match(line) or MOVE.match(line):
            break
        elif line.strip():
            out.append(line.strip())
    return "\n".join(out)


# A command to type that names no session: it types into the writer's own pane.
TYPED_HERE = re.compile(r"\btype `([^`\n]+)`(?: here)?(?=[.,;:]|[ \t]*(?:\n|$))", re.I)
ADVISOR = ("\"Type `{cmd}`.\" types into the advisor's own pane. "
           "Name the session it goes to: \"Type `{cmd}` in session NN.\"")


def advisor_typed(text: str) -> list:
    """Each command but /9-stop an advisor's turn hands me to type with no session named."""
    # It would type into the advisor's own pane, which only I type into.
    return [m.group(1) for m in TYPED_HERE.finditer(text) if m.group(1).split()[0] not in OWN]


# The command that ends a session: talking.md's "one command ends it".
OWN = ("/9-stop",)


# What names the step a Wait needs, beside a second sentence.
NEED = re.compile(r"\b(?:then|needs?|waits? (?:on|for)|once|before|until)\b", re.I)
UNNEEDED = ("Your Wait names session {nn}'s work, and no step you need from it. Name the step it waits "
            "on, as \"Wait: session 05 speaks next. I answer its turn then.\" Nothing needed → the work "
            "goes on: thinking.md's \"A neighbour is not a block\".")


def moved(text: str) -> str:
    """The Your move section on one line, or "" when the turn holds none."""
    lines = outside(text)
    at = next((i for i in range(len(lines) - 1, -1, -1) if MOVE.match(lines[i])), None)
    if at is None:
        return ""
    said = [MOVE.match(lines[at]).group(1)] + lines[at + 1:]
    return " ".join(x.strip() for x in said if x.strip())


# A move's pronoun. One of BARE before a noun, as "both runs", is none: FREE says what follows it alone.
PRONOUN = re.compile(r"\b(?:it|its|itself|they|them|their|theirs|themselves|both|these|those|this|that)\b", re.I)
BARE = ("both", "these", "those", "this", "that")
FREE = re.compile(r"\s*(?:$|[.,;?!)]|(?:now|then|next|today|tonight|first|at|in|into|on|to|and|as|with|before|after|once|"
                  r"is|are|was|were|has|have|need|needs|end|ends|finish|finishes|pass|land|lands|go|goes|wait|waits)\b)",
                  re.I)
# Words naming nothing, so no pronoun repeats them. An unlisted word passes as a name, so a doubt holds no turn.
EMPTY = set("""a an the i you we me my your our us and or but so then now once when while if as at in on to of for
    from by with before after until till about into over under than not no yes is are was were be been am do does did
    may can could should shall will would must have has had let please just also only again first last here there today
    tonight together whole alone back out up down off all each every one two three four five six seven eight nine ten
    next what which who how why where whether ruling action answer wait confirm agree""".split())
# What comes right before a verb, so the word after it names nothing.
SUBJECT = (":", ".", ";", ",", "", "i", "you", "we", "to", "then", "now", "also", "and", "may", "shall", "should", "can")
# A lone session that acts on "it" or "them" is never what it acts on.
ACTS_ON = re.compile(r"\bsession \d{2}\s+\w+s\s+(?:it|them|both|these|those|this|that)\b", re.I)
PRONOUNS = ("Your move says \"{word}\", and nothing before it there names what \"{word}\" is. I rule from that line "
            "alone: write the name in its place, as \"Ruling: Codex may write your library.\", never "
            "\"Ruling: I build both now.\" Nine words too few → a second short sentence.")


def named(before: str) -> bool:
    """Whether the words before a pronoun hold a name it may repeat."""
    last = ""
    for word in re.findall(r"[\w'’]+|[.:;,]", before):
        low = word.lower()
        if low[0].isalnum() and low not in EMPTY and not low.endswith("ly") and (low.isdigit() or last not in SUBJECT):
            return True
        last = low
    return False


def unnamed(text: str) -> str:
    """The first pronoun in the move repeating no name that line gave before it, or ""."""
    # A quote and a code span are names, and their own pronouns none.
    said = re.sub(r"\"[^\"]*\"|“[^”]*”|`[^`]*`", " 1 ", moved(text)).replace("*", "")
    stuck = [m.end() for m in ACTS_ON.finditer(said) if not named(said[:m.start()])]
    for m in PRONOUN.finditer(said):
        if m.group(0).lower() in BARE and not FREE.match(said[m.end():]):
            continue
        if m.end() in stuck or not named(said[:m.start()]):
            return m.group(0)
    return ""


def unneeded(text: str, session_id: str) -> list:
    """Each other session a one-sentence Wait names with no step it needs from its work."""
    said = moved(text)
    if not re.match(r"\W*wait\b", said, re.I) or NEED.search(said) or len(sentences(said)) > 1:
        return []
    import follow
    import registry
    import successor
    # A driven session waits on its driver's next words: no step of it is missing.
    held = registry.entries()
    me = registry.number_of(session_id, held) or ""
    return [nn for nn in follow.sessions(follow.PAGED.sub("", said)) if nn not in (me, successor.driven(me, held))]


def advisor(session_id: str) -> bool:
    """Whether this session holds the advisor's seat: its name ends in advisor."""
    try:
        import registry
        n = registry.number_of(session_id)
        return bool(n) and (registry.entries().get(n) or {}).get("title", "").endswith("-advisor")
    except Exception:
        return False


def inside(text: str) -> list:
    """Each hand-off line written as a copy block's first or last line."""
    # There the copy takes it, and the page draws no button.
    found, block, fenced = [], None, False
    for line in text.split("\n"):
        if FENCE.match(line):
            fenced = not fenced
        elif fenced:
            continue
        elif "START COPY" in line:
            block = []
        elif "END COPY" in line and block is not None:
            ends = [x.strip() for x in block if x.strip()]
            found += [x for x in {*ends[:1], *ends[-1:]} if HANDOFF.match(x)]
            block = None
        elif block is not None:
            block.append(line)
    return found


def handed(text: str) -> list:
    """Each line of a copy block right under "Send to session NN."."""
    # I read those words before I send them, so they count; no other copy block does.
    out, block, inblock, fenced, last = [], None, False, False, ""
    for line in text.split("\n"):
        if FENCE.match(line):
            fenced = not fenced
        elif fenced:
            continue
        elif "START COPY" in line:
            inblock, block = True, [] if SEND.match(last) else None
        elif "END COPY" in line and inblock:
            out += block or []
            inblock = False
        elif inblock:
            if block is not None:
                block.append(line)
        elif line.strip():
            last = line.strip()
    return out


def late(text: str) -> str:
    """The first line after Your move and its own lines, or nothing."""
    lines, fenced, at = text.split("\n"), False, None
    for i, line in enumerate(lines):
        if FENCE.match(line):
            fenced = not fenced
        elif not fenced and MOVE.match(line):
            at = i
    if at is None:
        return ""
    rest, i = lines[at + 1:], 0
    if not MOVE.match(lines[at]).group(1):
        while i < len(rest) and not rest[i].strip():
            i += 1
    while i < len(rest) and rest[i].strip() and not LABEL.match(rest[i]) and not TITLE.match(rest[i]) \
            and "START COPY" not in rest[i]:
        i += 1
    while i < len(rest) and not rest[i].strip():
        i += 1
    if i < len(rest) and "START COPY" in rest[i]:
        while i < len(rest) and "END COPY" not in rest[i]:
            i += 1
        i += 1
    after = [line.strip() for line in rest[i:] if line.strip()]
    return after[0] if after else ""


def faults(text: str) -> list:
    """Each fault as (kind, count, what the hold says); a title naming an item counts 0."""
    told, title_seen = [], False
    for line in prose(text):
        if (m := TITLE.match(line)) and not title_seen:
            title_seen = True
            if ITEM_TITLE.search(m.group(1)):
                told.append(("title", 0, f"Your title \"{m.group(1)}\" names an item or a verdict. "
                                         f"Title the turn by its subject, {TITLE_MAX} words or fewer."))
            elif (count := title_words(m.group(1))) > TITLE_MAX:
                told.append(("title", count, f"Your title \"{m.group(1)}\" has {count} words. "
                                             f"Cut it to {TITLE_MAX} words or fewer."))
            continue
        for shown, count in sentences(line):
            if count > SENTENCE_HOLD:
                told.append(("sentence", count, f"This sentence has {count} words: \"{shown}\". "
                                                f"Cut it to {SENTENCE_MAX} words or fewer. Never split it."))
    for line in handed(text):
        for shown, count in sentences(line):
            if count > SENTENCE_HOLD:
                told.append(("sentence", count, f"This sentence, handed to another session, has {count} words: "
                                                f"\"{shown}\". Cut it to {SENTENCE_MAX} words or fewer. Never split it."))
    n = body(text)
    if n > BODY_MAX:
        told.append(("body", n, LONG.format(n=n, max=BODY_MAX)))
    for line in inside(text):
        told.append(("handoff", 0, f"The hand-off \"{line}\" sits inside the copy markers. Move it to the line "
                                   f"above the opening marker: inside, the copy takes it, and no button draws."))
    after = late(text)
    if after:
        told.append(("late", 0, f"Text follows Your move: \"{after}\". Move it above Your move, which comes last."))
    if word := unnamed(text):
        told.append(("pronoun", 0, PRONOUNS.format(word=word)))
    for word in fillers(text):
        told.append(("filler", 0, f"\"{word}\" is filler: it earns no place. Cut it."))
    return told


def lesson(found: list) -> str:
    """One line naming what was held, for the session's next turn."""
    parts = []
    counts = sorted({n for kind, n, _ in found if kind == "sentence"})
    if counts:
        listed = str(counts[-1]) if len(counts) == 1 else \
            ", ".join(map(str, counts[:-1])) + f" and {counts[-1]}"
        parts.append(f"sentences of {listed} words")
    if any(kind == "late" for kind, _, _ in found):
        parts.append("text after Your move")
    if any(kind == "title" and not n for kind, n, _ in found):
        parts.append("a title naming an item, not its subject")
    parts += [f"a title of {n} words" for kind, n, _ in found if kind == "title" and n]
    parts += [f"a body of {n} sentences" for kind, n, _ in found if kind == "body"]
    if any(kind == "handoff" for kind, _, _ in found):
        parts.append("a hand-off inside the copy markers")
    if any(kind == "running" for kind, _, _ in found):
        parts.append("a Running section unchanged")
    if any(kind == "wait" for kind, _, _ in found):
        parts.append("a Wait naming no step it needs")
    if any(kind == "pronoun" for kind, _, _ in found):
        parts.append("a pronoun in Your move naming nothing")
    if any(kind == "filler" for kind, _, _ in found):
        parts.append("a filler word")
    return (f"Your last turn was held for {'; '.join(parts)}. "
            f"Keep each sentence to {SENTENCE_MAX} words as you write.")


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(event, dict):
        sys.exit(0)
    if hook.again(event):
        sys.exit(0)
    said = event.get("last_assistant_message") or ""
    found = faults(said)
    now = running(said)
    if now and now == running(transcripts.last_turn(event.get("transcript_path") or "")):
        found.append(("running", 0, SAME))
    if advisor(event.get("session_id") or ""):
        found += [("advisor", 0, ADVISOR.format(cmd=c)) for c in advisor_typed(said)]
    if found and not typist.read(event.get("session_id") or ""):
        found = []
    # A Wait naming no step it needs stalls the work, read or not: no wording.
    found += [("wait", 0, UNNEEDED.format(nn=nn)) for nn in unneeded(said, event.get("session_id") or "")]
    if found:
        told = [said for _, _, said in found]
        count(event.get("session_id") or "", told)
        turn_lessons.leave(event.get("session_id") or "", lesson(found))
        redo = MOVE_IT if any(kind == "body" for kind, _, _ in found) else REDO
        print(json.dumps({"decision": "block", "reason": "\n".join(told + [WHY, redo, UNSEEN])}))


def count(session_id: str, told: list) -> None:
    """One line per hold. A failure loses the line, never the hold."""
    try:
        import registry
        session = registry.number_of(session_id) or session_id
    except Exception:
        session = session_id
    project = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.dirname(CLAUDE)
    path = os.path.join(project, ".claude", "state", "turn-shape", "holds.jsonl")
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a") as f:
            f.write(json.dumps({"time": time.strftime("%Y-%m-%dT%H:%M:%S"), "session": session,
                                "held": told}) + "\n")
    except OSError:
        pass


if __name__ == "__main__":
    main()
