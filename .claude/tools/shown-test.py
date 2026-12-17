#!/usr/bin/env python3
"""Check hooks/shown.py holds a move asking me to act on what it never names."""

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


def run(message: str, transcript: str = TRANSCRIPT) -> str:
    event = {"last_assistant_message": message, "stop_hook_active": False, "session_id": "made-up-id",
             "transcript_path": transcript}
    out = subprocess.run([sys.executable, HOOK], input=json.dumps(event), capture_output=True, text=True)
    return json.loads(out.stdout)["reason"] if out.stdout.strip() else ""


def turn(body: str, move: str) -> str:
    return f"# Proposals weighed\n\n{body}\n\n**Your move**\n\n{move}"


class Shown(unittest.TestCase):
    # Guards: "take that session's proposals", with nothing named. Items laid out,
    # a wave named, or nothing to name passes.
    def test_only_a_move_naming_nothing_is_held(self):
        said = turn("I approve every change session 01 made.",
                    "Action: take session 01's proposals, edit that line, then send.")
        self.assertIn("act on proposals, but names none", run(said))
        print("held: proposals asked with none named")
        said = turn("**9 · A page gains one part: Ready for**\n\nOne line changes.",
                    "Action: take session 01's proposals on session 02's page, then send.")
        self.assertEqual(run(said), "")
        self.assertEqual(run(turn("Both hold.", "Action: send my verdicts on session 02's wave 4.")), "")
        for move in ("Ruling: I launch two cheap test sessions.", "Wait: session 05 speaks next.",
                     "Action: press Launch on 1100."):
            self.assertEqual(run(turn("It holds.", move)), "", move)
        print("passed: items laid out, a wave named, or nothing to name")

    # Guards: hooks/plain.py's holds, now this hook's: a bare item number, a file's line number.
    # A body names an item, so its words may follow; a move asks one, and is read apart.
    def test_a_bare_item_or_a_files_line_in_the_body_is_held(self):
        wait = "Wait: session 05 speaks next."
        got = run(turn("Items 61 and 62 wait.", wait))
        self.assertIn("names items 61 and 62 with no title", got)
        self.assertEqual(run(turn("I built item 55, Release needs no review step.", wait)), "")
        self.assertEqual(run(turn("**55 · Release needs no review step**\n\nI built item 55.", wait)), "")
        got = run(turn("Save only works after Submit, recipes-rules.ts:1181.", wait))
        self.assertIn("shows me recipes-rules.ts:1181", got)
        self.assertEqual(run(turn("Save works after Submit.\n\n**Done**\n\n- recipes-rules.ts:1181: the guard.",
                                  wait)), "")
        both = run(turn("Items 61 and 62 wait, at recipes-rules.ts:1181.", wait))
        self.assertIn("with no title", both)
        self.assertIn("recipes-rules.ts:1181", both)
        self.assertEqual(run(turn("It holds.", "Answer: rule items 19 to 24, still on your page.")).count(
            "with no title"), 0)
        print("held: a bare item, a file's line, both in one hold; passed: a titled item, a path under Done")

    # Guards: twelve turns: "fix 3", "type 3", "the stash", "a card", which I
    # could not follow. A label laid out or followed by its words passes, a word defined passes.
    # "Seat", "fold", "Member Type 1" and a line my own buttons type pass.
    def test_a_numbered_label_or_a_coined_word_unexplained_is_held(self):
        wait = "Wait: session 05 speaks next."
        self.assertIn("names fix 3 without laying it out", run(turn("I built fix 3.", wait)))
        self.assertIn("type 3", run(turn("It holds.", "Ruling: ship type 3.")))
        self.assertIn("says stash undefined", run(turn("Your work sits in the stash.", wait)))
        self.assertIn("card", run(turn("The card shows it.", wait)))
        for body in ("I built fix 3, the login copy.", "**3 · The login copy**\n\nI built fix 3.",
                     "1. Open it.\n2. Press it.\n\nSteps 1 to 2 are mine.",
                     "A stash is a saved copy of your changes. Your work sits in the stash.",
                     "The card (one box on your page) shows it.", "Pay by credit card.",
                     "Member Type 1 funds it.", "The seat folds in its work.",
                     "Send to session 30.", "Type `/9-stop 22 23` here."):
            self.assertEqual(run(turn(body, wait)), "", body)
        self.assertEqual(run(turn("It holds.", "Ruling: resume the drive. Say \"Resume the drive.\"")), "")
        print("held: a numbered label, a coined word; passed: each laid out, defined or ours")

    # Guards: a session showed me a misaligned screen it never measured.
    # A turn taking a picture says its verdict; one with no picture is never asked.
    def test_a_picture_taken_with_no_verdict_is_held(self):
        shot = os.path.join(tempfile.mkdtemp(), "shot.jsonl")
        with open(shot, "w") as f:
            f.write(json.dumps({"type": "user", "message": {"role": "user", "content": "Walk it."}}) + "\n")
            f.write(json.dumps({"type": "assistant", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "t1", "name": "mcp__playwright__browser_run_code_unsafe",
                 "input": {"code": "await page.screenshot({path: 'walk/console/home/home/01-home.png'})"}}]}}) + "\n")
        wait = "Wait: session 05 speaks next."
        self.assertIn("took a picture, and says no verdict", run(turn("The home screen loads.", wait), shot))
        for body in ("The header sits 4 pixels left of the grid.", "The home screen matches the prototype."):
            self.assertEqual(run(turn(body, wait), shot), "", body)
        self.assertEqual(run(turn("The home screen loads.", wait)), "")
        print("held: a picture with no verdict; passed: a measure, a match, no picture")


if __name__ == "__main__":
    unittest.main()
