#!/usr/bin/env python3
"""shown.py — a turn asking me to rule an item it never shows, pointing me back to an earlier turn, showing me a bare item number, a file's line number, a numbered label or a coined word undefined, or a picture unchecked, is held."""

# Anything technical reaches me in plain words, each number restated, as talking.md rules.
# Its last words come from last_assistant_message: the transcript may not hold them yet when this runs.
# An item on a wave still open on my page passes: my page holds it whole.

import json
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import follow  # noqa: E402
import hook  # noqa: E402
import items  # noqa: E402
import registry  # noqa: E402
import transcripts  # noqa: E402
import typist  # noqa: E402
import waves  # noqa: E402
from sentences import UNSEEN, LABEL, outside, undefined, unlaid  # noqa: E402

# A file, its line, and maybe a range: "recipes-rules.ts:1181", "page.py:12-30".
LINED = re.compile(r"\b[\w./-]+\.(?:py|ts|tsx|js|jsx|md|json|swift|sh|css|html|sql|yml|yaml|txt):\d+(?:-\d+)?\b")


def plain_lines(text: str) -> list:
    """The body's prose lines before Your move: no fence, copy block, Done or sources."""
    # Your move is read apart: a move asks its items, and unshown() reads it.
    out, done = [], False
    for line in outside(text):
        if transcripts.MOVE.match(line):
            break
        if LABEL.match(line):
            done = line.strip().strip("*").strip().lower() == "done"
            continue
        if done or re.match(r"^\s*(\*\*)?sources\b", line, re.I):
            continue
        out.append(line)
    return out


def plain(last: str, words: str) -> list:
    """What the last message shows me unplain: a file's line, a bare item number. WORDS is the turn."""
    lines = plain_lines(last)
    told = []
    if paths := sorted({m.group(0) for line in [*lines, transcripts.move(last)] for m in LINED.finditer(line)}):
        told.append(f"Your turn shows me {', '.join(paths)}. Say each in plain words instead; "
                    "a path with its line goes under Done or on a sources line only.")
    if bare := items.bare("\n".join(lines), words):
        told.append(f"Your turn names {'; '.join(bare)} with no title. Give each item its title "
                    "once, like \"item 55, Release needs no review step\".")
    if labels := unlaid(last, words):
        told.append(f"Your turn names {'; '.join(labels)} without laying it out. Lay each out in "
                    "this turn, like \"3 · its title\", or follow it with its own words, like \"fix 3, the login copy\".")
    if coined := undefined(last, words):
        told.append(f"Your turn says {', '.join(coined)} undefined. Define each in one line, in this "
                    "turn: \"a stash is …\", \"stash: …\", or a bracket.")
    return told


# A picture a session takes: a browser's screenshot, or one saved under walk/.
SHOT = re.compile(r"screenshot", re.I)
WALKED = re.compile(r"walk/[^\"'\s]*\.png")
# A verdict on it: what it measured, or that it matches.
VERDICT = re.compile(r"\b\d+\s*(?:px|pixels?)\b|\bmatch(?:es|ed)?\b|\bmeasured\b", re.I)


def shots(path: str) -> int:
    """How many pictures this turn took, by its tool calls. 0 when its start is out of reach."""
    taken = 0
    for d in reversed(registry.tail(path)):
        if d.get("isCompactSummary") or transcripts.opener(d):
            break
        content = (d.get("message") or {}).get("content") if d.get("type") == "assistant" else None
        for b in content if isinstance(content, list) else []:
            if not (isinstance(b, dict) and b.get("type") == "tool_use") or b.get("name") == "Read":
                continue
            asked = json.dumps(b.get("input") or {})
            taken += bool(SHOT.search(b.get("name") or "") or WALKED.search(asked)
                          or (b.get("input") or {}).get("action") == "screenshot")
    return taken


def unchecked(path: str, words: str) -> list:
    """A turn that took a picture and says no verdict on it."""
    if not shots(path) or VERDICT.search(words):
        return []
    return ["Your turn took a picture, and says no verdict on it. Read it, test it against what it "
            "should show, and say your verdict in one sentence: what you measured, in pixels, or that it matches."]


def on_page(session_id: str, words: str) -> set:
    """The item numbers still open on my page: this session's own wave, and each session's the turn names."""
    me = registry.number_of(session_id or "", registry.entries())
    out = set()
    for nn in {me, *follow.sessions(words)} - {None}:
        wave, _, head, listed = waves.newest(nn)
        if wave and not head.get("sent") and not head.get("closed"):
            out |= {int(it["n"]) for it in listed if str(it.get("n", "")).isdigit()}
    return out

# A move that asks me something. A Wait asks nothing.
ASKS = re.compile(r"^(Ruling|Answer|Action)\b")
# What a move may ask me to act on without a number, and a wave it may name instead.
THINGS = re.compile(r"\b(proposals?|verdicts?|feedbacks?|edits?|questions?|items?)\b", re.I)
WAVE = re.compile(r"\bwaves?\s+\d+", re.I)
# A move pointing me at an earlier turn for what it asks, and a page that holds it whole instead.
BACK = re.compile(r"\b(?:last|previous|earlier|prior)\s+(?:turn|message|reply)\b|\bas above\b|\bearlier\b", re.I)
PAGE = re.compile(r"\bpage\b", re.I)


def unnamed(move: str, words: str) -> str:
    """What the move asks me to act on with no number, no item laid out and no wave named, or ""."""
    if items.asked(move) or items.HEADING.search(words) or WAVE.search(move):
        return ""
    m = THINGS.search(move)
    return m.group(1) if m else ""


def said(path: str):
    """Every word the transcript holds of this turn. None when its start is out of reach."""
    words = []
    for d in reversed(registry.tail(path)):
        if d.get("isCompactSummary"):
            return None
        if transcripts.opener(d):
            return "\n".join(reversed(words))
        if d.get("type") == "assistant":
            words.append(transcripts.texts(d.get("message") or {}))
    return None


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(event, dict):
        sys.exit(0)
    if hook.again(event):
        sys.exit(0)
    before = said(event.get("transcript_path") or "")
    last = event.get("last_assistant_message") or ""
    words = last if before is None else before + "\n" + last
    told = plain(last, words)
    if before is not None:
        told += unshown(transcripts.move(last or words), words, event.get("session_id") or "")
    if told and not typist.read(event.get("session_id") or ""):
        told = []
    # A picture unchecked is work undone, no wording: held wherever it was taken.
    if before is not None:
        told += unchecked(event.get("transcript_path") or "", words)
    if told:
        print(json.dumps({"decision": "block", "reason": " ".join(told) + " " + UNSEEN}))


def unshown(move: str, words: str, session_id: str) -> list:
    """What the move asks that the turn never shows: a thing it names no number for, or its items."""
    if not ASKS.match(move):
        return []
    if BACK.search(move) and not WAVE.search(move) and not PAGE.search(move):
        return ["Your move points me back to an earlier turn. "
                "Show what it asks me to use in this turn, whole, above your move."]
    if thing := unnamed(move, words):
        return [f"Your move asks me to act on {thing}, but names none. "
                "Lay out each one above your move, under \"N · its title\", or name the wave it sits on."]
    missing = [n for n in items.asked(move) if not items.laid_out(n, words)]
    if missing:
        open_now = on_page(session_id, words)
        missing = [n for n in missing if n not in open_now]
    if not missing:
        return []
    named = " and ".join(str(n) for n in missing)
    them = "it" if len(missing) == 1 else "each"
    return [f"Your move asks item{'s' if len(missing) > 1 else ''} {named}. This turn never shows {them}. "
            f"Lay {them} out whole, above your move, under \"{missing[0]} · its title\". "
            "Every part it was laid out with, and where I open its picture. "
            "Open on another session's page → name that session instead, and lay nothing out."]


if __name__ == "__main__":
    main()
