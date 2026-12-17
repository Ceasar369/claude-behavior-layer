#!/usr/bin/env python3
"""send-file.py — refuses SendUserFile, in every session."""

# A file it sends never reaches 1100, so I never see it: a picture goes on the Screenshots tab.

import json
import os
import sys

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import hook  # noqa: E402


def main() -> None:
    try:
        event = json.load(sys.stdin)
    except Exception:
        return
    if not isinstance(event, dict) or event.get("tool_name") != "SendUserFile":
        return
    hook.answering = "PreToolUse"
    hook.done("SendUserFile is never used: its file never reaches 1100. Save a picture as "
              ".claude/state/sessions/NN/walk/<area>/<section>/<journey>/<number>-<name>.png. "
              "1100 shows it on your Screenshots tab.")


if __name__ == "__main__":
    main()
