#!/usr/bin/env python3
"""Check hooks/agent-grant.py lets any session run four agents at once, and refuses a fifth or one naming no model."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "agent-grant.py")
LAUNCHED = "Async agent launched successfully.\nagentId: a1\nThe agent is working in the background."


def use(i: str) -> dict:
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": i, "name": "Agent", "input": {}}]}}


def result(i: str, text: str, error: bool = False) -> dict:
    return {"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": i, "is_error": error, "content": [{"type": "text", "text": text}]}]}}


def notified(i: str) -> dict:
    return {"type": "user", "message": {"content": f"<task-notification>\n<tool-use-id>{i}</tool-use-id>\n"
                                                   "<status>completed</status>\n</task-notification>"}}


def call(lines: list, me: str = "now", **said) -> str:
    """One Agent call from a session on no team, after its transcript's LINES: the refusal, or "" when it passes."""
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl") as f:
        f.write("".join(json.dumps(d) + "\n" for d in lines))
        f.flush()
        event = {"session_id": "none", "transcript_path": f.name, "tool_name": "Agent", "tool_use_id": me,
                 "tool_input": {"subagent_type": "Explore", "model": "sonnet", **said}}
        got = subprocess.run([sys.executable, HOOK], input=json.dumps(event), capture_output=True, text=True, check=True)
    return json.loads(got.stdout)["hookSpecificOutput"]["permissionDecisionReason"] if got.stdout else ""


class Four(unittest.TestCase):
    # Guards: agents started without end, fifty-four at once across nine sessions.
    def test_four_run_and_a_fifth_is_refused_until_one_ends(self):
        four = [d for i in range(4) for d in (use(f"t{i}"), result(f"t{i}", LAUNCHED))]
        for n in range(4):
            self.assertEqual(call(four[:n * 2]), "")
        got = call(four)
        self.assertIn("Refused: this session runs 4 agents, and 4 run at once at most.", got)
        self.assertEqual(call(four + [notified("t1")]), "")
        self.assertEqual(call(four[:7] + [result("t3", "Found it.")]), "")
        self.assertEqual(call(four[:7] + [result("t3", "Refused: x", error=True)]), "")
        print("passed: four helpers, one by one. The fifth:", got)

    # Guards: five called in one step, each counting the others, all refused.
    def test_five_called_together_pass_four(self):
        five = [use(f"t{i}") for i in range(5)]
        self.assertEqual([bool(call(five, me=f"t{i}")) for i in range(5)], [False] * 4 + [True])

    # Guards: an agent taking its session's own dear model, unnamed.
    def test_a_model_is_named_by_the_call_or_its_agent_file(self):
        self.assertIn("names no model", call([], model=""))
        self.assertEqual(call([], model="", subagent_type="verify-helper"), "")


if __name__ == "__main__":
    unittest.main()
