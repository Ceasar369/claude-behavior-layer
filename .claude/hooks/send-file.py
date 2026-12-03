#!/usr/bin/env python3
"""send-file.py — refuses SendUserFile, in every session.

A PreToolUse hook, matcher SendUserFile. A file it sends never reaches
1100, so I never see it. A picture I ask for goes on the session's
Screenshots tab, as .claude/rules/talking.md says. The session reads the
refusal as the call's answer. Any other event, a broken one too, passes
in silence.
"""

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
