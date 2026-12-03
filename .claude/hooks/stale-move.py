#!/usr/bin/env python3
"""stale-move.py — a turn whose move names a sent or closed wave, a stopped session, verdicts its page lacks or lines it never shows, rules on another session's page, or that hands a session's words again unchecked, is held once.

A Stop hook, on every turn's end. talking.md, under Your move: a move shown
before is checked again where it lives, before it shows again, what
it asks shows in its turn, and an item handed to another session's wave
ends on a Wait naming it. This reads the turn's Your move section, and
each wave or session it names. my-advisor and team-answer put each
verdict on its page, signed with the session's number, before the move
asks me to send them.

    held:   "Answer: rule wave 3."                this session's wave 3, closed
    held:   "Ruling: rule the ending on session 42's page."
                                                  another session's page, open or not
    held:   "Wait: session 42's wave 1 folds."    its wave file reads sent
    held:   "Wait: session 22 speaks next."       folder 22 holds no record
    held:   "Action: send my verdicts on session 42's page."
                                                  its open wave holds no verdict signed by this session
    held:   "Action: type those three lines in session 02."
                                                  the turn holds no copy block
    held:   "Send to session 42.", said by an earlier turn too, and no
            `transcript.py new 42`, copy or wait run since
    passes: "Wait: session 44 speaks next."       its process ended, its record stands
    passes: "Action: send my verdicts on session 42's page."
                                                  its open wave holds a verdict signed by this session
    passes: "Type `/9-session-stop` in session 20."  its line shows inline

A repeated hand-off reads this session's transcript, only on a turn
holding "Send to session NN.".

A session stops through /9-session-stop or /reaper, which delete its folder
whole. A session gone, its process ended, keeps its record: it is not
stopped. A wave its file does not hold is never judged. A turn held once
ends the second time, so it never loops.
"""

import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import follow  # noqa: E402
import registry  # noqa: E402
import transcripts  # noqa: E402
import waves  # noqa: E402
from sentences import outside  # noqa: E402
from transcripts import MOVE  # noqa: E402

# A Ruling or an Answer on another session's page: that session carries it, and reads red for it.
RELAYED = re.compile(r"^(?:ruling|answer)\b[^\n]*?\bsession (\d{2})['’]s (?:page|wave)\b", re.I | re.M)
THEIR_WAVE = re.compile(r"\bsession (\d{2})['’]s wave (\d+)\b", re.I)
OWN_WAVE = re.compile(r"\bwave (\d+)\b", re.I)
VERDICTS = re.compile(r"\bmy verdicts on session (\d{2})['’]s page\b", re.I)
SIGNED = re.compile(r"^by: (\d{2})$", re.M)
# Lines to type in a session, never shown inline: "type those three lines in session 02".
TYPE_IN = re.compile(r"\btype\b(?!\s+`)[^\n`]*?\bin session (\d{2})\b", re.I)
# The hand-off shape, talking.md's: "Send to session 42."
SEND_TO = re.compile(r"\bSend to session (\d{2})\.")
# A read of session NN's conversation: transcript.py new, copy or wait, naming NN.
CHECKED = r"\btranscript\.py\s+(?:new|copy|wait)\b[^\n;&|]*\b{nn}\b"


def move(text: str) -> str:
    """The Your move section, last in the turn: no fence, no copy block."""
    lines = outside(text)
    at = next((i for i in range(len(lines) - 1, -1, -1) if MOVE.match(lines[i])), None)
    return "" if at is None else "\n".join(lines[at:])


def unchecked(text: str, path: str) -> list:
    """Each session an earlier turn handed words to, handed again with no read of its conversation since."""
    out = []
    for nn in dict.fromkeys(SEND_TO.findall("\n".join(outside(text)))):
        ran = transcripts.since_said(path, f"Send to session {nn}.")
        if ran is not None and not any(re.search(CHECKED.format(nn=nn), c) for c in ran):
            out.append(nn)
    return out


def wave_state(nn: str, k: str) -> str:
    """"sent at 16:58" or "closed at 17:02", from the wave's file, or nothing while it is open."""
    path = os.path.join(waves.folder(nn), f"wave-{int(k)}.md")
    try:
        with open(path) as f:
            head, _ = waves.parse(f.read())
        at = time.strftime("%H:%M", time.localtime(os.path.getmtime(path)))
    except OSError:
        return ""
    return f"closed at {at}" if head.get("closed") else f"sent at {at}" if head.get("sent") else ""


def stopped(nn: str) -> bool:
    return not os.path.isfile(os.path.join(registry.folder(nn), registry.RECORD))


def unsigned(nn: str, mine: str) -> str:
    """Why session nn's page lacks my verdicts, or nothing when its open wave holds one."""
    wave, _, head, items = waves.newest(nn)
    if not wave or head.get("sent"):
        return f"session {nn}'s page, which holds no wave waiting on me"
    signed = SIGNED.findall("\n".join(x.get("proposed", "") for x in [head, *items]))
    return "" if mine in signed else f"session {nn}'s page, which holds no verdict signed {mine}"


def held(text: str, session_id: str, path: str = "") -> str:
    """The hold's reason, naming each stale thing the turn names, or nothing."""
    said = move(text)
    found, missing = [], []
    typed = [] if "START COPY" in text else list(dict.fromkeys(TYPE_IN.findall(said)))
    again = unchecked(text, path) if path else []
    mine = registry.number_of(session_id) if VERDICTS.search(said) else None
    for nn in VERDICTS.findall(said) if mine else []:
        if why := unsigned(nn, mine):
            missing.append(why)
    said = VERDICTS.sub("my verdicts", said)
    me = registry.number_of(session_id) if RELAYED.search(said) else None
    relayed = [nn for nn in dict.fromkeys(RELAYED.findall(said)) if me and nn != me]
    for nn, k in THEIR_WAVE.findall(said):
        state = wave_state(nn, k)
        if state:
            found.append(f"session {nn}'s wave {k}, {state}")
    rest = THEIR_WAVE.sub(lambda m: f"session {m.group(1)}", said)
    own = OWN_WAVE.findall(rest)
    nn = registry.number_of(session_id) if own else None
    for k in own if nn else []:
        state = wave_state(nn, k)
        if state:
            found.append(f"wave {k}, {state}")
    for n in follow.sessions(rest):
        if stopped(n):
            found.append(f"session {n}, stopped: it holds no record")
    if not (found or missing or typed or again or relayed):
        return ""
    told = [f"Your move names {f}." for f in dict.fromkeys(found + missing)]
    told += ["Name what waits now."] if found else []
    told += [f"Your move asks me to rule on session {nn}'s page. Its ruling waits there, and session {nn} "
             "reads red for it. End on a Wait naming that wave." for nn in relayed]
    told += ["Put each verdict on its page first, through team-answer."] if missing else []
    told += [f"Your move asks me to type lines in session {nn}, and this turn shows none. "
             "Show them in a copy block above it." for nn in typed]
    told += [f"You handed session {nn}'s words in an earlier turn. Read its conversation first: "
             f"`python3 .claude/tools/transcript.py new {nn}`. Its words arrived → drop the hand-off."
             for nn in again]
    return "\n".join(told + ["Write your whole answer again, each one fixed, then end your turn."])


def main() -> None:
    try:
        event = json.load(sys.stdin)
        if event.get("stop_hook_active"):
            sys.exit(0)
        reason = held(event.get("last_assistant_message") or "", event.get("session_id") or "",
                      event.get("transcript_path") or "")
    except Exception:
        sys.exit(0)
    if reason:
        print(json.dumps({"decision": "block", "reason": reason}))


if __name__ == "__main__":
    main()
