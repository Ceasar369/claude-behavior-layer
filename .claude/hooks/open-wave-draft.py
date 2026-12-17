#!/usr/bin/env python3
"""open-wave-draft.py — a turn drafting words for a session whose clarify wave waits on me is held once."""

# talking.md: an opinion on another session's open wave sits on that wave, never in chat for me to copy.
# A turn held once ends the second time, so it never loops.

import json
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import ties  # noqa: E402
import waves  # noqa: E402
from sentences import UNSEEN, SEND_TO, outside  # noqa: E402

SHAPE = re.compile(rf"\b{SEND_TO}\b")
TOOL = "python3 .claude/tools/clarify-page.py"
NAMED = re.compile(r"\bsessions?\s+(\d{1,2})\b", re.I)
VERDICT = re.compile(r"\b(?:item\s+)?\d{1,2}\b\s*[:·—–-]\s*\**\s*(?:agree|agreed|feedback)\b"
                     r"|\bitem\s+\d{1,2}\b[^.\n]{0,60}\b(?:agree|agreed|feedback)\b", re.I)


def drafted(said: str) -> list:
    """Each session the turn hands me words for, outside fences and copy blocks."""
    return sorted(set(SHAPE.findall("\n".join(outside(said)))))


def unfenced(said: str) -> str:
    """The turn without its fences and code spans: a command shown proposes nothing."""
    out, fenced = [], False
    for line in said.split("\n"):
        if line.lstrip().startswith("```"):
            fenced = not fenced
        elif not fenced:
            out.append(re.sub(r"`[^`\n]+`", "", line))
    return "\n".join(out)


def laid_out(said: str) -> list:
    """Each session the turn names, when it lays out a verdict anywhere outside fences."""
    text = unfenced(said)
    return sorted({f"{int(n):02d}" for n in NAMED.findall(text)}) if VERDICT.search(text) else []


def proposed(path: str, nn: str) -> bool:
    """Whether this turn ran clarify-page.py's propose for session NN, read from its transcript's tail."""
    ran = re.compile(rf"clarify-page\.py\s+propose\s+0?{int(nn)}\b")
    for d in reversed(registry.tail(path)):
        content = (d.get("message") or {}).get("content")
        if d.get("type") == "user" and not d.get("isMeta") and not (isinstance(content, list) and any(
                isinstance(b, dict) and b.get("type") == "tool_result" for b in content)):
            return False
        if d.get("type") == "assistant" and isinstance(content, list) and any(
                isinstance(b, dict) and b.get("type") == "tool_use"
                and ran.search(str((b.get("input") or {}).get("command", ""))) for b in content):
            return True
    return False


def waiting(nn: str) -> int:
    """Session NN's newest wave, while it waits on me: neither sent nor closed. 0 otherwise."""
    wave, _, head, _ = waves.newest(nn)
    return wave if wave and not head.get("sent") and not head.get("closed") else 0


def answers_for(me: str, nn: str, held: dict) -> bool:
    """Whether session ME rules NN's items with me: my advisor, NN's launcher, or team-answer's for NN."""
    if held.get(me, {}).get("title", "").endswith("-advisor") or ties.launcher(nn, held) == me:
        return True
    ids = {nn, plans.owners(held).get(nn, ("", ""))[1]} - {""}
    return any(os.path.isfile(os.path.join(registry.folder(me), "answers", f"{k}.md")) for k in ids)


def reason(said: str, me: str, held: dict, path: str = "") -> str:
    """Why the turn is held, or "" when it passes. PATH is its transcript."""
    lines, handed = [], drafted(said)
    for nn in sorted(set(handed) | (set(laid_out(said)) - {me})):
        if not (wave := waiting(nn)) or (nn not in handed and proposed(path, nn)):
            continue
        note = f"`{TOOL} propose {nn} --note --by {me}`, its words on stdin"
        lines.append(
            f"Session {nn}'s wave {wave} waits on my page. Put each verdict under its item: "
            f"`{TOOL} propose {nn} --item N --agree|--feedback --by {me}`. Put your point as its side note: {note}."
            if answers_for(me, nn, held) else
            f"Session {nn}'s wave {wave} waits on my page. Put your words on it as a side note: "
            f"{note}. Words changing what its items rest on answer the wave whole: add `--whole`. "
            f"Never rule its items.")
    if not lines:
        return ""
    return " ".join(lines) + (" Drop the hand-off, its copy block, and verdicts laid out in chat. "
                              f"Say in one line where they sit. {UNSEEN}")


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        sys.exit(0)
    if not isinstance(event, dict) or hook.again(event):
        sys.exit(0)
    held = registry.entries()
    me = registry.number_of(event.get("session_id") or "", held)
    if not me:
        sys.exit(0)
    if why := reason(event.get("last_assistant_message") or "", me, held, event.get("transcript_path") or ""):
        print(json.dumps({"decision": "block", "reason": why}))


if __name__ == "__main__":
    main()
