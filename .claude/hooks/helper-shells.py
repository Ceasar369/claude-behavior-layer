#!/usr/bin/env python3
"""helper-shells.py — refuses a helper's report while a background shell of its own runs, unnamed in it."""

# Its session never learns of a helper's leftover shell, and a stop from outside wakes both again,
# so the helper stops it itself, before it reports.

import json
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402
import shells  # noqa: E402


def left(event: dict) -> list:
    """Each task of this helper's still running, unnamed in its report."""
    report = str((event.get("tool_input") or {}).get("message") or "")
    said = os.path.join(str(event["transcript_path"]).removesuffix(".jsonl"), "subagents",
                        f"agent-{event['agent_id']}.jsonl")
    tasks, ended = [], set()
    with open(said, encoding="utf-8", errors="replace") as f:
        for line in f:
            if '"tool_result"' in line and (m := shells.TASK_ID.search(line)):
                tasks.append(m.group(1))
            elif "<task-notification>" in line and (m := shells.NOTICE.search(line)):
                ended.add(m.group(1))
    open_ = [t for t in tasks if t not in ended and t not in report]
    if not open_:
        return []
    live = shells.running(int(os.environ.get("CLAUDE_PID") or 0))
    return [t for t in open_ if t in live]


def main() -> None:
    try:
        event = json.load(sys.stdin)
        tasks = left(event) if event.get("agent_id") and event.get("tool_name") == "SubagentHandback" else []
    except Exception:
        sys.exit(0)
    if not tasks:
        sys.exit(0)
    one = len(tasks) == 1
    names = " and ".join(tasks)
    hook.answering = "PreToolUse"
    hook.done(f"Refused: your background command{'' if one else 's'} {names} still run{'s' if one else ''}. "
              f"Stop {'it' if one else 'each'} with TaskStop, then report again. A command your session "
              f"still needs stays: name its ID, {names}, in your report.")


if __name__ == "__main__":
    main()
