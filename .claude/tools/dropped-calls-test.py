#!/usr/bin/env python3
"""Check hooks/dropped-calls.py sends a session on after a message dropped its call, and leaves a real stop alone."""

import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(CLAUDE, "lib"))
import registry  # noqa: E402

spec = importlib.util.spec_from_file_location("dropped_calls", os.path.join(CLAUDE, "hooks", "dropped-calls.py"))
dropped = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dropped)

# Both refusals, word for word as Claude Code writes them.
CUT = "The user doesn't want to take this action right now. STOP what you are doing and wait for the user to tell you how to proceed."
NO = ("The user doesn't want to proceed with this tool use. The tool use was rejected (eg. if it was a file edit, the "
      "new_string was NOT written to the file). STOP what you are doing and wait for the user to tell you how to proceed.")


def user(content, **marks) -> dict:
    return {"type": "user", "message": {"role": "user", "content": content}, **marks}


def said(text: str) -> dict:
    return {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}


def call(key: str, command: str, name: str = "Bash") -> dict:
    return {"type": "assistant", "message": {"role": "assistant", "content": [
        {"type": "tool_use", "id": key, "name": name, "input": {"command": command}}]}}


def refused(key: str, words: str, **marks) -> dict:
    return user([{"type": "tool_result", "tool_use_id": key, "is_error": True, "content": words}], **marks)


def cut(key: str) -> dict:
    """A call a landing message dropped."""
    return refused(key, CUT, toolDenialKind="cancelled", interruptedBySendNow=True)


ASK = user("List the folder.")
MESSAGE = user("Session 13 reports: the page is mended.")
STOPPED = user([{"type": "text", "text": "[Request interrupted by user for tool use]"}])
IDLE = said("The call was refused, so I stopped.")


def stop(*records, active: bool = False) -> str:
    """The hook's reason as a made-up session's turn ends, or "" when it passes."""
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as f:
        f.writelines(json.dumps(r) + "\n" for r in records)
    out = io.StringIO()
    event = {"session_id": "id-01", "transcript_path": f.name, "stop_hook_active": active}
    with contextlib.redirect_stdout(out), patch("sys.stdin", io.StringIO(json.dumps(event))), \
            contextlib.suppress(SystemExit):
        dropped.main()
    os.remove(f.name)
    return json.loads(out.getvalue())["reason"] if out.getvalue() else ""


class DroppedCalls(unittest.TestCase):
    # Guards: a session whose call a message dropped read it as my stop, and stood idle for hours.
    def test_a_session_whose_call_a_message_dropped_goes_on(self):
        self.assertIn("ls /tmp", stop(ASK, call("a", "ls /tmp"), cut("a"), MESSAGE, IDLE))
        # Other work done since never hides the call left behind, nor does a second message dropping a second call.
        self.assertIn("ls /tmp", stop(ASK, call("a", "ls /tmp"), cut("a"), MESSAGE, call("b", "pwd"), IDLE))
        both = stop(ASK, call("a", "ls /tmp"), cut("a"), MESSAGE, call("b", "pwd"), cut("b"), MESSAGE, IDLE)
        self.assertIn("ls /tmp", both)
        self.assertIn("pwd", both)
        ran = user([{"type": "tool_result", "tool_use_id": "b", "content": "/tmp"}])
        self.assertIn("ls /tmp", stop(ASK, call("a", "ls /tmp"), cut("a"), MESSAGE, call("b", "pwd"), ran, MESSAGE, IDLE))
        # A long turn's drop sits further back than the tail a hook reads.
        far = [call("c", "pwd"), user([{"type": "tool_result", "tool_use_id": "c", "content": "x" * registry.TAIL}])]
        self.assertIn("ls /tmp", stop(ASK, call("a", "ls /tmp"), cut("a"), MESSAGE, *far, IDLE))

    def test_a_call_taken_up_again_or_an_older_turns_passes(self):
        self.assertEqual(stop(ASK, call("a", "ls /tmp"), cut("a"), MESSAGE, call("b", "ls /tmp"), said("Listed.")), "")
        self.assertEqual(stop(ASK, call("a", "ls /tmp"), cut("a"), MESSAGE, IDLE, ASK, said("Hello.")), "")

    def test_a_real_stop_holds(self):
        self.assertEqual(stop(ASK, call("a", "ls /tmp"), refused("a", NO, toolDenialKind="user-rejected"), STOPPED, MESSAGE, IDLE), "")
        self.assertEqual(stop(ASK, call("a", "ls /tmp"), refused("a", NO, toolDenialKind="user-rejected"), IDLE), "")
        self.assertEqual(stop(ASK, call("a", "ls /tmp"), cut("a"), STOPPED, MESSAGE, IDLE), "")
        # My stop line wins, even marked as a drop's.
        both = [refused("a", NO, toolDenialKind="user-rejected", interruptedBySendNow=True), {**STOPPED, "interruptedBySendNow": True}]
        self.assertEqual(stop(ASK, call("a", "ls /tmp"), *both, MESSAGE, IDLE), "")

    def test_a_guards_refusal_stands(self):
        self.assertEqual(stop(ASK, call("a", "ls /tmp"), refused("a", "Refused: this file is live."), IDLE), "")

    def test_a_turn_is_held_once(self):
        told = user("Stop hook feedback:\nYour call was dropped.", isMeta=True)
        self.assertEqual(stop(ASK, call("a", "ls /tmp"), cut("a"), MESSAGE, IDLE, told, IDLE, active=True), "")


if __name__ == "__main__":
    unittest.main()
