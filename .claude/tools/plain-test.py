#!/usr/bin/env python3
"""Check hooks/plain.py holds a turn once for a listed technical word it never defines."""

import json
import os
import subprocess
import sys
import unittest

HOOK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hooks", "plain.py")


def run(message: str, again: bool = False) -> str:
    event = {"last_assistant_message": message, "stop_hook_active": again}
    out = subprocess.run([sys.executable, HOOK], input=json.dumps(event), capture_output=True, text=True)
    return json.loads(out.stdout)["reason"] if out.stdout.strip() else ""


class Plain(unittest.TestCase):
    # Guards: twice I had to ask what "deploy" and "saving" meant.
    def test_a_technical_word_undefined_is_held_once(self):
        said = "# Logo waits\n\nThe logo still needs a deploy.\n\n**Your move**\n\nWait: session 07 works."
        held = run(said)
        print(f"held: {held}")
        self.assertIn("says deploy undefined", held)
        self.assertEqual(run(said, again=True), "")
        print("passed: the same turn, held once already")
        self.assertIn("says save undefined", run("Its six files are unsaved."))
        defined = said.replace("The logo", "A deploy is sending our finished code to the sandbox server. The logo")
        self.assertEqual(run(defined), "")
        print("passed: the same turn, defining deploy in plain words")
        for plain in ("Saving means writing your changes to disk for good. Its six files are unsaved.",
                      "I ran `ship-deploy`.", "You asked \"What does saving mean?\""):
            self.assertEqual(run(plain), "", plain)


if __name__ == "__main__":
    unittest.main()
