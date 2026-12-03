#!/usr/bin/env python3
"""turn-shape.py — a turn with a long sentence or body, a title naming an item, a late Your move, a hand-off inside a copy block or an unchanged Running is held once.

A Stop hook, on every turn's end. CLAUDE.md, under Communication, sets the
turn's shape: nine words at most in every sentence, and Your move always
last. A title's length is never held.

    held:   a body sentence of thirteen words or more
    held:   a title opening on "Item 7", or ending on a verdict word
    held:   "**Your move**", its line, then "**Done**" below it
    held:   a Running section word for word the last turn's

The title is the turn's one "#" heading; a "##" heading is never one.
Every other prose line counts: the body, an item's lines, a list's lines, Done,
Running and Your move. So does a copy block right under "Send to session
NN.": I read those words before I send them. A table's rows, fences, every
other copy block, quoted lines,
quoted words, an item's title and code spans are skipped. An item's title
is a line wholly bold, or one opening with its number, as "3 · Its title".
A copy block right under Your move is its hand-off, never text after it.
An advisor's command to type that names no session is held: it would
type into the advisor's own pane, which only I type into.
A body past fourteen sentences, eight asked, counted before Done, Running, Your move or a
wave's first item, is held: an explanation moves into clarify-items, one idea per item,
several rulings there too, a side subject and anything else is cut,
never parked on my agenda.
A hand-off line, as "Send to session 03.", written as a copy block's first
or last line is held: the copy would take it, and the page draws no button.
A Running section is compared with the last turn's, read from this
session's transcript only on a turn holding one: talking.md shows Running
only when it changed.
The hold names each sentence it counted, and its count, so one retry is
enough. It says why the shape matters, and that only the wording changes:
the work is never redone. A turn held once ends the second time, so it
never loops.
Each hold is one line in .claude/state/turn-shape/holds.jsonl: its time,
its session's number or id, and what it held. The hold rate is read there.
Each hold also leaves its session one lesson line in lessons.json, keyed
by session id. hooks/turn-reminder.py adds it to my next message, once.
The counting is lib/sentences.py's, which tools/clarify-page.py shares.
"""

import json
import os
import re
import sys
import time

SENTENCE_MAX, BODY_MAX = 9, 8
# A body is held only past BODY_HELD sentences: room for a slip.
BODY_HELD = 14
# A sentence is held only past HELD words: room for a slip.
HELD = 12

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(CLAUDE, "lib"))
import transcripts  # noqa: E402
import turn_lessons  # noqa: E402
from items import HEADING  # noqa: E402
from sentences import FENCE, LABEL, outside, prose, sentences  # noqa: E402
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
SEND = re.compile(r"^Send to session \d{2}\.$")
# A line in one of talking.md's five hand-off shapes, whole.
HANDOFF = re.compile(r"^(?:Send to session \d{2}\.|Send my verdicts on session \d{2}['’]s page\.|"
                     r"Type `[^`\n]+`(?: here| in session \d{2})?\.|Paste `[^`\n]+` into [^\n]+\.)$")


# Where the body ends: Done, Running, Your move, or a wave's first item.
BODY_ENDS = re.compile(r"^\s*\*\*(?:Done|Running)[.:]?\*\*\s*$", re.I)
LONG = ("Your body has {n} sentences. CLAUDE.md allows {max}. An explanation goes into the skill "
        "clarify-items, one idea per item: chat keeps each item's title. Several rulings go there too. "
        "A side subject is cut, never parked. Anything else, cut.")


def body(text: str) -> int:
    """The body's sentences: every prose line after the title, before Done,
    Running, Your move, or a wave's first item. A list's line is one or more."""
    lines = []
    for line in outside(text):
        if MOVE.match(line) or BODY_ENDS.match(line) or HEADING.match(line):
            break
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
    """Each command an advisor's turn hands me to type with no session named.
    Its own stop, /9-session-stop, is the one it may hand me for itself."""
    return [m.group(1) for m in TYPED_HERE.finditer(text) if m.group(1).split()[0] != "/9-session-stop"]


def advisor(session_id: str) -> bool:
    """Whether this session holds the advisor's seat: its name ends in advisor."""
    try:
        import registry
        n = registry.number_of(session_id)
        return bool(n) and (registry.entries().get(n) or {}).get("title", "").endswith("-advisor")
    except Exception:
        return False


def inside(text: str) -> list:
    """Each hand-off line written as a copy block's first or last line,
    where the copy takes it and the page draws no button."""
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
    """Each line of a copy block right under "Send to session NN.". Every
    other copy block, a command or a file to paste, is never counted."""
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
    """Each fault as (kind, count, what the hold says): kind is sentence, body, handoff or late."""
    told, title_seen = [], False
    for line in prose(text):
        if (m := TITLE.match(line)) and not title_seen:
            title_seen = True
            if ITEM_TITLE.search(m.group(1)):
                told.append(("title", 0, f"Your title \"{m.group(1)}\" names an item or a verdict. "
                                         "Title the turn by its subject, five words or fewer."))
            continue
        for shown, count in sentences(line):
            if count > HELD:
                told.append(("sentence", count, f"This sentence has {count} words: \"{shown}\". "
                                                f"Cut it to {SENTENCE_MAX} words or fewer. Never split it."))
    for line in handed(text):
        for shown, count in sentences(line):
            if count > HELD:
                told.append(("sentence", count, f"This sentence, handed to another session, has {count} words: "
                                                f"\"{shown}\". Cut it to {SENTENCE_MAX} words or fewer. Never split it."))
    n = body(text)
    if n > BODY_HELD:
        told.append(("body", n, LONG.format(n=n, max=BODY_MAX)))
    for line in inside(text):
        told.append(("handoff", 0, f"The hand-off \"{line}\" sits inside the copy markers. Move it to the line "
                                   f"above the opening marker: inside, the copy takes it, and no button draws."))
    after = late(text)
    if after:
        told.append(("late", 0, f"Text follows Your move: \"{after}\". Move it above Your move, which comes last."))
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
    if any(kind == "title" for kind, _, _ in found):
        parts.append("a title naming an item, not its subject")
    parts += [f"a body of {n} sentences" for kind, n, _ in found if kind == "body"]
    if any(kind == "handoff" for kind, _, _ in found):
        parts.append("a hand-off inside the copy markers")
    if any(kind == "running" for kind, _, _ in found):
        parts.append("a Running section unchanged")
    return (f"Your last turn was held for {'; '.join(parts)}. "
            f"Keep each sentence to {SENTENCE_MAX} words as you write.")


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(event, dict):
        sys.exit(0)
    if event.get("stop_hook_active"):
        sys.exit(0)
    said = event.get("last_assistant_message") or ""
    found = faults(said)
    now = running(said)
    if now and now == running(transcripts.last_turn(event.get("transcript_path") or "")):
        found.append(("running", 0, SAME))
    if advisor(event.get("session_id") or ""):
        found += [("advisor", 0, ADVISOR.format(cmd=c)) for c in advisor_typed(said)]
    if found:
        told = [said for _, _, said in found]
        count(event.get("session_id") or "", told)
        turn_lessons.leave(event.get("session_id") or "", lesson(found))
        redo = MOVE_IT if any(kind == "body" for kind, _, _ in found) else REDO
        print(json.dumps({"decision": "block", "reason": "\n".join(told + [WHY, redo]) +
                          "\nWrite your whole answer again, each one fixed, then end your turn."}))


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
