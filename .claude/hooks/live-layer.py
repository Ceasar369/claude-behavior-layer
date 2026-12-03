#!/usr/bin/env python3
"""live-layer.py — refuses an edit of a live layer file, in every session.

A PreToolUse hook, matcher Edit|Write|NotebookEdit, with no skill behind
it. A saved edit of my layer reaches every running session at its next
call, half-built or not. So a fix is built in the session's own copy, and
lands whole, through tools/fix.py. The layer is lib/fix.py's: .claude/ but
each session's own work, CLAUDE.md, and the playbook.

A session's own folder, under .claude/state/, stays free to write. So
does every file outside the layer, and every file of a copy: a session
working inside one edits it freely.

The refusal names the same file in the session's copy, and the commands
that make the copy and land it. The session reads it as the call's
answer. Any other event, a broken one too, passes in silence.
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import fix  # noqa: E402
import hook  # noqa: E402
import registry  # noqa: E402

TOOLS = ("Edit", "Write", "NotebookEdit")


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        return
    if not isinstance(event, dict) or event.get("tool_name") not in TOOLS:
        return
    call = event.get("tool_input") or {}
    path = call.get("file_path") or call.get("notebook_path") or ""
    if not isinstance(path, str) or not path or os.path.exists(os.path.join(hook.ROOT, fix.BASE)):
        return
    full = os.path.realpath(os.path.join(str(event.get("cwd") or hook.ROOT), path))
    rel = os.path.relpath(full, os.path.realpath(hook.ROOT))
    if rel.startswith(os.pardir) or not fix.layer(rel):
        return
    nn = registry.number_of(event.get("session_id") or "") or "NN"
    hook.answering = "PreToolUse"
    hook.done(f"Refused: {rel} is a live layer file. Every running session would meet this edit at "
              f"its next call. Edit it in your copy: {os.path.join(fix.home(hook.ROOT, nn), rel)}. "
              f"No copy yet: python3 .claude/tools/fix.py copy {nn}. Then fix.py check {nn}. "
              f"Nothing refuses it → fix.py land {nn}, at once.")


if __name__ == "__main__":
    main()
