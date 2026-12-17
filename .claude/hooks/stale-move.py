#!/usr/bin/env python3
"""stale-move.py — a turn whose move names a sent or closed wave, a stopped session, verdicts its page lacks or lines it never shows, rules on another session's page, hands a session's words again unchecked, or drops a draft I asked, is held once."""

# A Wait naming an idle session waits on nothing: idle, it runs nothing that ends the wait.
# The behaviour axioms hear a change, never poll for it, so a timer this turn set is held.
# A driven session hears its driver alone. A turn held once ends the second time, so it never loops.

import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import drive  # noqa: E402
import follow  # noqa: E402
import hook  # noqa: E402
import registry  # noqa: E402
import transcripts  # noqa: E402
import waves  # noqa: E402
import sentences  # noqa: E402
from sentences import outside  # noqa: E402
from transcripts import MOVE  # noqa: E402

# A Ruling or an Answer on another session's page: that session carries it, and reads red for it.
RELAYED = re.compile(r"^(?:ruling|answer)\b[^\n]*?\bsession (\d{2})['’]s (?:page|wave)\b", re.I | re.M)
THEIR_WAVE = re.compile(r"\bsession (\d{2})['’]s wave (\d+)\b", re.I)
OWN_WAVE = re.compile(r"\bwave (\d+)\b", re.I)
VERDICTS = re.compile(r"\bmy verdicts on session (\d{2})['’]s page\b", re.I)
SIGNED = re.compile(r"^by: (\d{2})$", re.M)
# A move asking my press on a launch page: "Action: press Launch on rows BA, BB and BC, on 1100."
PRESS = re.compile(r"\bpress Launch\b")
# Lines to type in a session, never shown inline: "type those three lines in session NN".
TYPE_IN = re.compile(r"\btype\b(?!\s+`)[^\n`]*?\bin session (\d{2})\b", re.I)
# The hand-off shape, talking.md's: "Send to session NN."
SEND_TO = re.compile(rf"\b{sentences.SEND_TO}\.")
# A move asking me to say something to a session, in any other shape: "Answer: tell session NN yes, in its pane."
TELL = re.compile(r"^(?:answer|action)\s*:\s*(?:tell|answer|reply to|say to|confirm to|ask|message)\b"
                  r"[^\n]*?\bsession (\d{2})\b", re.I | re.M)
# Verdicts placed on a session's page, handed in any other words: "Ruling: send my two feedbacks on session NN's page."
WORDED = re.compile(r"\bsend my (?!verdicts on session)[^\n]*?\bon session (\d{2})['’]s page\b", re.I)
# A read of session NN's conversation: transcript.py new, copy or wait, naming NN.
CHECKED = r"\btranscript\.py\s+(?:new|copy|wait)\b[^\n;&|]*\b{nn}\b"
# A move that waits.
WAITS = re.compile(r"^wait\b", re.I)
# The tools that set a timer, and a background command sleeping before it rechecks.
TIMERS = ("ScheduleWakeup", "CronCreate")
SLEEP = re.compile(r"(?<![\w-])sleep\s+\d")


# My words asking a draft for a session: "draft ... session NN", "words for session N".
ASKED = re.compile(r"\bdraft\w*\b[^.?!\n]{0,60}?\bsession (\d{1,2})\b|"
                   r"\b(?:words|message|reply|note) for session (\d{1,2})\b", re.I)


def asked(path: str) -> list:
    """Each session my message opening this turn asks a draft for; a line my page's buttons type asks none."""
    got = transcripts.back(path, lambda records: any(transcripts.opener(d) for d in records))
    start = next((d for d in reversed(got) if transcripts.opener(d)), None)
    said = transcripts.mine(start) if start else ""
    if not said or sentences.buttoned(said):
        return []
    return list(dict.fromkeys(f"{int(a or b):02d}" for a, b in ASKED.findall(said)))


def dropped(text: str, path: str, me: str) -> list:
    """Each session I asked a draft for that this turn hands no "Send to session NN." copy block."""
    # One another session drives, or whose wave waits on me, takes its words there, not here.
    out = []
    for nn in asked(path):
        if nn == me or re.search(rf"Send to session {nn}\.\s*\n(?:\s*\n)*[^\n]*START COPY", text):
            continue
        wave, _, head, _ = waves.newest(nn)
        if drivers([nn], me) or (wave and not head.get("sent")):
            continue
        out.append(nn)
    return out


def drivers(aimed: list, me: str) -> list:
    """Each session AIMED that a session but ME drives, by its record, as (number, its driver)."""
    import successor  # the drive's record, read only when a turn hands words
    return [(nn, mm) for nn in aimed if (mm := successor.driven(nn)) and mm != me]


def sits_idle(nn: str) -> bool:
    """Whether session NN runs, and sits idle at its prompt, as 1100 draws it."""
    import page  # 1100's own reader, named only when a Wait names a session
    mine = registry.entries().get(nn) or {}
    rec = registry.claude_records().get(mine.get("session_id") or "")
    return bool(rec) and page.live_state(rec, mine)[0] == "idle"


def idle_named(text: str, session_id: str) -> list:
    """Each other session a Wait move names that sits idle."""
    said = move(text)
    if not WAITS.match(transcripts.move(said)):
        return []
    me = registry.number_of(session_id)
    return [n for n in follow.sessions(follow.PAGED.sub("", said)) if n != me and not stopped(n) and sits_idle(n)]


def timers(path: str) -> list:
    """Each timer this turn set, by its tool, since what started the turn."""
    got = transcripts.tail(path)
    start = next((i for i in range(len(got) - 1, -1, -1) if transcripts.opener(got[i])), None)
    out = []
    for d in got[start + 1:] if start is not None else []:
        for b in (d.get("message") or {}).get("content") or [] if d.get("type") == "assistant" else []:
            if not isinstance(b, dict) or b.get("type") != "tool_use":
                continue
            given = b.get("input") or {}
            if b.get("name") in TIMERS:
                out.append(b["name"])
            elif b.get("name") == "Bash" and given.get("run_in_background") and SLEEP.search(given.get("command") or ""):
                out.append("a background command holding a sleep")
    return list(dict.fromkeys(out))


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


# A move asking me to stop a session: "/9-stop NN", "stop session NN", "stop sessions NN and NN".
STOP_IT = re.compile(r"/9-stop((?:\s+\d{2})+)|\bstop sessions?\s+((?:\d{2}(?:,\s*|\s+and\s+|\s+)?)+)", re.I)


def gone_stops(said: str) -> list:
    """Each session the move asks me to stop that already ended: no record, or no Claude running it."""
    live = None
    out = []
    for m in STOP_IT.finditer(said):
        for nn in re.findall(r"\d{2}", m.group(1) or m.group(2) or ""):
            rec = registry.entries().get(nn)
            if rec is not None:
                live = registry.claude_records() if live is None else live
            if (rec is None or not registry.pid_of(rec, live)) and nn not in out:
                out.append(nn)
    return out


def unsigned(nn: str, mine: str) -> str:
    """Why session nn's open wave lacks a verdict signed MINE, or my answer, on some item, or ""."""
    # A side note signs no item: alone, it would pass unsigned items.
    wave, _, head, items = waves.newest(nn)
    if not wave or head.get("sent"):
        return f"session {nn}'s page, which holds no wave waiting on me"
    left = [it["n"] for it in items
            if not waves.answered(it) and mine not in SIGNED.findall(it.get("proposed", ""))]
    if not left:
        return ""
    named = f"item {left[0]} holds" if len(left) == 1 else f"items {', '.join(left[:-1])} and {left[-1]} hold"
    return f"session {nn}'s page, where {named} no verdict signed {mine}"


def lacking(said: str, session_id: str) -> list:
    """Each page a move's "send my verdicts" names that still lacks one, with why."""
    mine = registry.number_of(session_id) if VERDICTS.search(said) else None
    return [why for nn in dict.fromkeys(VERDICTS.findall(said)) if mine and (why := unsigned(nn, mine))]


def place(missing: list, mine: str) -> list:
    """What a turn is told for each page lacking its verdicts: the way through."""
    return [f"Your move names {why}." for why in missing] + [
        "Put each verdict under its item first, through team-answer: `python3 .claude/tools/clarify-page.py "
        f"propose NN --item N --agree|--feedback --by {mine}`. A refusal names what to read or check. "
        "One you cannot place → drop this move, and name its item to me."]


def held(text: str, session_id: str, path: str = "") -> str:
    """The hold's reason, naming each stale thing the turn names, or nothing."""
    said = move(text)
    found = []
    typed = [] if "START COPY" in text else list(dict.fromkeys(TYPE_IN.findall(said)))
    again = unchecked(text, path) if path else []
    # A hand-off to a session another session drives: its driver answers it, and nobody else hands it words.
    aimed = list(dict.fromkeys(SEND_TO.findall(text) + TYPE_IN.findall(said)))
    holds = drivers(aimed, registry.number_of(session_id)) if aimed else []
    missing = lacking(said, session_id)
    # A press its own paused drive refuses: lib/drive.py's state, as tools/launch-page.py's ready() reads it.
    paused = bool(PRESS.search(said)) and drive.state(registry.number_of(session_id) or "") == "paused"
    # Verdicts placed there, handed in words my page buttons not.
    worded = list(dict.fromkeys(WORDED.findall(said)))
    said = VERDICTS.sub("my verdicts", said)
    me = registry.number_of(session_id) if RELAYED.search(said) else None
    relayed = [nn for nn in dict.fromkeys(RELAYED.findall(said)) if me and nn != me and nn not in worded]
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
    for n in gone_stops(said):
        if f"session {n}, stopped: it holds no record" not in found:
            found.append(f"session {n}, already closed: nothing runs it")
    idle = idle_named(text, session_id)
    timed = timers(path) if path else []
    lost = dropped(text, path, registry.number_of(session_id)) if path else []
    # Words for a session, asked of me with no hand-off: my page buttons only talking.md's shape.
    told_to = [nn for nn in dict.fromkeys(TELL.findall(said)) if nn not in SEND_TO.findall(text)]
    if not (found or missing or typed or again or relayed or idle or timed or holds or lost or told_to or worded or paused):
        return ""
    told = ["Your move asks me to press Launch, and your drive is paused: my press launches nothing. Say so "
            "in your turn, and end on \"Ruling: resume the drive when you choose. Say 'Resume the drive.'\""
            ] if paused else []
    told += [f"Your move names {f}." for f in dict.fromkeys(found)]
    told += ["Name what waits now."] if found else []
    told += place(missing, registry.number_of(session_id)) if missing else []
    told += [f"Your Wait names session {n}, which sits idle at its prompt: nothing it runs ends your wait. "
             f"Read its last turn, `python3 .claude/tools/transcript.py new {n}`, and name who moves next."
             for n in idle]
    told += [f"You set a timer this turn: {', '.join(timed)}. A change is heard, never polled. Stop the "
             "timer by its id, and hear the session through `transcript.py wait` instead."] if timed else []
    told += [f"Your move asks me to rule on session {nn}'s page. Its ruling waits there, and session {nn} "
             "reads red for it. End on a Wait naming that wave." for nn in relayed]
    told += [f"Your move asks me to type lines in session {nn}, and this turn shows none. "
             "Show them in a copy block above it." for nn in typed]
    told += [f"Session {mm} drives session {nn}. Say it to session {mm}, hand session {nn} nothing."
             for nn, mm in holds]
    told += [f"You handed session {nn}'s words in an earlier turn. Read its conversation first: "
             f"`python3 .claude/tools/transcript.py new {nn}`. Its words arrived → drop the hand-off."
             for nn in again]
    told += [f"I asked a draft for session {nn}, and this turn hands none. Write it as \"Send to session {nn}.\", "
             "above a copy block holding its words. It is my send: never a Ruling." for nn in lost]
    told += [f"Your move asks me to say something to session {nn}, and my page buttons no such words. Hand them "
             f"as \"Send to session {nn}.\", above a copy block holding its words. Your move is then "
             f"\"Action: send the message above to session {nn}.\"" for nn in told_to]
    told += [f"Your move hands me what you placed on session {nn}'s page, in words my page buttons not. Write it "
             f"as \"Action: send my verdicts on session {nn}'s page.\"" for nn in worded]
    return "\n".join(told + [sentences.UNSEEN])


def main() -> None:
    try:
        event = json.load(sys.stdin)
        text, sid = event.get("last_assistant_message") or "", event.get("session_id") or ""
        if hook.again(event):
            # A turn held once ends, but for verdicts its move still sends unplaced.
            missing = lacking(move(text), sid)
            reason = "\n".join(place(missing, registry.number_of(sid)) + [sentences.UNSEEN]) if missing else ""
        else:
            reason = held(text, sid, event.get("transcript_path") or "")
    except Exception:
        sys.exit(0)
    if reason:
        print(json.dumps({"decision": "block", "reason": reason}))


if __name__ == "__main__":
    main()
