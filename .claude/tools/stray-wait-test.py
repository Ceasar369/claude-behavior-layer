#!/usr/bin/env python3
"""Check hooks/stray-wait.py refuses a wait run in the foreground or beside anything, and passes the wait alone."""

import contextlib
import importlib.util
import io
import json
import os
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location("stray_wait", os.path.join(os.path.dirname(HERE), "hooks", "stray-wait.py"))
HOOK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HOOK)

WAIT = "python3 .claude/tools/transcript.py wait --awake"


def call(command: str, background: bool = True, raw: str = "") -> str:
    """A Bash call, as the hook answers it: its refusal, or "" when it passes."""
    tool_input = {"command": command, **({"run_in_background": True} if background else {})}
    event = raw or json.dumps({"session_id": "me", "tool_name": "Bash", "tool_input": tool_input})
    out = io.StringIO()
    with contextlib.redirect_stdout(out), patch("sys.stdin", io.StringIO(event)):
        try:
            HOOK.main()
        except SystemExit:
            pass
    said = out.getvalue()
    return json.loads(said)["hookSpecificOutput"]["permissionDecisionReason"] if said else ""


class StrayWaitTest(unittest.TestCase):
    # Guards: a stray wait woke on a session's done, into /dev/null, and its seat never woke.
    # A wait beside anything is refused too.
    def test_a_foreground_wait_or_one_beside_anything_is_refused(self):
        said = call(WAIT, background=False)
        self.assertIn("Refused", said)
        self.assertIn("run_in_background: true", said)
        for command in (WAIT + " > /dev/null", "cd /tmp && " + WAIT, WAIT + "; echo done",
                        WAIT + " | tail -5", WAIT + "\necho done", "sleep 5; " + WAIT,
                        "python3 .claude/tools/transcript.py wait 11 --since 2026-11-30T18:00:00 2>&1 &"):
            with self.subTest(command):
                self.assertIn("Refused", call(command))

    # Guards: the wait alone in the background, a command only naming the wait, or a broken
    # event refused.
    def test_the_wait_alone_and_everything_else_pass(self):
        for command in (WAIT, "python3 .claude/tools/transcript.py wait 23 --since 2026-11-30T18:00:00",
                        "python3 /Users/me/Projects/p/.claude/tools/transcript.py wait --awake --timeout 3000"):
            with self.subTest(command):
                self.assertEqual(call(command), "")
        for command in ('grep -n "transcript.py wait" .claude/skills/follow/SKILL.md',
                        "python3 .claude/tools/transcript.py new 11 --since 2026-11-30T18:00:00",
                        "python3 .claude/tools/transcript.py copy 11 --into 01"):
            with self.subTest(command):
                self.assertEqual(call(command, background=False), "")
        for raw in ("", "{not json", "null", "[]", json.dumps({"tool_input": None})):
            with self.subTest(raw):
                self.assertEqual(call("", raw=raw or " "), "")


if __name__ == "__main__":
    unittest.main()
