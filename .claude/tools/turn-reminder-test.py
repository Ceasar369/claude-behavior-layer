#!/usr/bin/env python3
"""Check hooks/turn-reminder.py asks for the skipped step when my words correct a break, and never on a line my page's buttons type."""

import json
import os
import subprocess
import sys
import unittest

HOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks", "turn-reminder.py")


def said(prompt: str) -> str:
    out = subprocess.run([sys.executable, HOOK], input=json.dumps({"prompt": prompt, "session_id": "made-up-id"}),
                         capture_output=True, text=True)
    return json.loads(out.stdout)["hookSpecificOutput"]["additionalContext"] if out.stdout.strip() else ""


class TurnReminder(unittest.TestCase):
    # Guards: a correction whose skipped step goes unnamed.
    def test_a_correction_asks_its_skipped_step_and_a_button_line_never(self):
        for prompt in ("Why did you hand me that step again?", "I told you to price it first.",
                       "Never ask my permission for that."):
            self.assertIn("the step you skipped", said(prompt), prompt)
        for prompt in ("Go on with the docs.", "/clarify-items Side note: never again a Ruling here.",
                       "Resume the drive."):
            got = said(prompt)
            self.assertIn("Title: ", got, prompt)
            self.assertNotIn("the step you skipped", got, prompt)
        print("asked: three corrections; passed: plain words, Send's line with its note, the drive's resume")

    # Guards: a night run's red that no morning turn says.
    def test_the_advisor_s_first_turn_past_three_opens_on_the_night_line_once_a_day(self):
        import importlib.util
        import tempfile
        spec = importlib.util.spec_from_file_location("reminder", HOOK)
        hook = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(hook)
        real = hook.roads.STATE
        hook.roads.STATE = tempfile.mkdtemp()
        self.addCleanup(setattr, hook.roads, "STATE", real)
        hook.roads.keep_night({"state": "skipped"})
        at_two, at_eight = (2026, 12, 11, 2, 0, 0, 0, 0, -1), (2026, 12, 11, 8, 0, 0, 0, 0, -1)
        self.assertEqual(hook.morning("01-advisor", at_two), "")
        self.assertEqual(hook.morning("07-docs", at_eight), "")
        self.assertEqual(hook.morning("01-advisor", at_eight),
                         "Open this turn with the night run's line, first: Night run: skipped, no code changed.")
        self.assertEqual(hook.morning("01-advisor", at_eight), "")


if __name__ == "__main__":
    unittest.main()
