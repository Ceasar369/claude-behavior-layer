#!/usr/bin/env python3
"""Check hooks/shown.py holds a move asking me to act on what it never
names, and passes one that names its items or its wave."""

import json
import os
import subprocess
import sys
import tempfile
import unittest

HOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks", "shown.py")
# A made-up transcript: my prompt alone, so the turn's words are its last message.
TRANSCRIPT = os.path.join(tempfile.mkdtemp(), "turn.jsonl")
with open(TRANSCRIPT, "w") as f:
    f.write(json.dumps({"type": "user", "message": {"role": "user", "content": "Go on."}}) + "\n")


def run(message: str) -> str:
    event = {"last_assistant_message": message, "stop_hook_active": False, "session_id": "made-up-id",
             "transcript_path": TRANSCRIPT}
    out = subprocess.run([sys.executable, HOOK], input=json.dumps(event), capture_output=True, text=True)
    return json.loads(out.stdout)["reason"] if out.stdout.strip() else ""


def turn(body: str, move: str) -> str:
    return f"# Proposals weighed\n\n{body}\n\n**Your move**\n\n{move}"


class Shown(unittest.TestCase):
    # Guards: 28 November's "take session 01's proposals", with nothing named.
    def test_a_move_naming_nothing_is_held(self):
        said = turn("I approve every change session 01 made.",
                    "Action: take session 01's proposals, edit that line, then send.")
        self.assertIn("act on proposals, but names none", run(said))
        print("held: proposals asked with none named")

    def test_items_laid_out_pass(self):
        said = turn("**9 · A page gains one part: Ready for**\n\nOne line changes.",
                    "Action: take session 01's proposals on session 02's page, then send.")
        self.assertEqual(run(said), "")

    def test_a_named_wave_passes(self):
        self.assertEqual(run(turn("Both hold.", "Action: send my verdicts on session 02's wave 4.")), "")

    def test_a_move_asking_nothing_named_passes(self):
        for move in ("Ruling: I launch two cheap test sessions.", "Wait: session 05 speaks next.",
                     "Action: press Launch on 1100."):
            self.assertEqual(run(turn("It holds.", move)), "", move)
        print("passed: items laid out, a wave named, or nothing to name")


if __name__ == "__main__":
    unittest.main()
