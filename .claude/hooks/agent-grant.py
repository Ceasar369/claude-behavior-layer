#!/usr/bin/env python3
"""agent-grant.py — refuses a session's fifth agent at once, and any agent with no model named."""

import json
import os
import re
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402
import transcripts  # noqa: E402

# The agents one session runs at once, as .claude/moments/thinking.md rules.
CAP = 4
# A background agent's launch answers its call at once; it ends at its task-notification.
BACKGROUND = "agent launched successfully"


def named(call: dict) -> bool:
    """Whether an Agent call names its model, itself or in its agent file."""
    if call.get("model"):
        return True
    try:
        with open(os.path.join(hook.ROOT, ".claude", "agents", f"{call.get('subagent_type')}.md")) as f:
            return bool(re.search(r"^model:\s*\S", f.read(2000), re.M))
    except OSError:
        return False


def content(d: dict) -> list:
    """A transcript line's content blocks, or none."""
    c = (d.get("message") or {}).get("content") if isinstance(d, dict) else None
    return [b for b in c if isinstance(b, dict)] if isinstance(c, list) else []


def running(path: str, me: str) -> int:
    """How many agents called before ME, in this transcript, still run."""
    # Five called together each see the others: only those before one count, so four pass.
    calls, ended, before = set(), set(), True
    try:
        with open(path, "rb") as f:
            lines = f.readlines()
    except OSError:
        return 0
    for line in lines:
        if b'"Agent"' not in line and not any(i.encode() in line for i in calls):
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        for b in content(d):
            if b.get("type") == "tool_use" and b.get("name") == "Agent":
                before = before and b.get("id") != me
                if before:
                    calls.add(b["id"])
            elif b.get("type") == "tool_result" and (b.get("is_error") or BACKGROUND not in json.dumps(b.get("content"))):
                ended.add(b.get("tool_use_id"))
        ended.update(transcripts.TOLD.findall(json.dumps(d)))
    return len(calls - ended)


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        return
    if not isinstance(event, dict) or event.get("tool_name") != "Agent":
        return
    hook.answering = "PreToolUse"
    if not named(event.get("tool_input") or {}):
        hook.done("Refused: this agent names no model. Name the cheapest that does its job well, then call again.")
    if (now := running(str(event.get("transcript_path") or ""), str(event.get("tool_use_id") or ""))) >= CAP:
        hook.done(f"Refused: this session runs {now} agents, and {CAP} run at once at most. "
                  "Wait for one to end, then call again.")


if __name__ == "__main__":
    main()
