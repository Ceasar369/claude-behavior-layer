#!/usr/bin/env python3
"""Check lib/ending.py's refusal of stopping words, and the tools that send words through it.

  ending-test.py
"""

import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import ending  # noqa: E402


def run(tool: str, *args: str, given: str = "") -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, os.path.join(HERE, tool), *args], input=given,
                          capture_output=True, text=True, timeout=60)


class Refused(unittest.TestCase):

    # Guards: the incident of 27 November: "Then stop" ended session 98, and its document went.
    def test_session_99s_side_note_is_refused(self):
        self.assertEqual(ending.refused("5. Then stop, and bring me no further wave."), ["stop"])

    def test_every_stopping_word_is_refused(self):
        for words, found in (("Halt and ask me.", ["Halt"]), ("Pause the drive.", ["Pause"]),
                             ("Kill sessions 3 and 4.", ["Kill"]), ("Quit now.", ["Quit"]),
                             ("Then exit.", ["exit"]), ("Close yourself once done.", ["Close yourself"]),
                             ("End your session.", ["End your session"]),
                             ("Then end your turn.", ["end your turn"]), ("Write it, then end.", ["then end"])):
            self.assertEqual(ending.refused(words), found, words)

    def test_the_two_commands_and_everything_else_pass(self):
        for words in ("Type `/9-session-stop` in session 20.", "/9-session-stop now", "/reaper 22 23",
                      "Stay idle.", "Its lint printed exit 0, then exit code 1.", "Close wave 2 once agreed.",
                      "Each end state and its proof.", "The walk is done at the project's end.",
                      "Session 18 ends the drive.", "The `ports.stop()` call frees it."):
            self.assertEqual(ending.refused(words), [], words)

    def test_the_refusal_names_the_word_and_what_to_write(self):
        said = ending.refusal(["stop"])
        for part in ('"stop"', "`/9-session-stop`", "`/reaper`", '"Stay idle."'):
            self.assertIn(part, said)


class Tools(unittest.TestCase):
    """Each tool refuses before it types, posts or writes anything."""

    def test_a_typed_line_is_refused(self):
        got = run("panes.py", "say", "--to", "NOPANE", "--line", "Then stop.")
        self.assertEqual(got.returncode, 1)
        self.assertIn('Refused: "stop"', got.stderr)

    def test_a_proposed_feedback_is_refused(self):
        got = run("clarify-page.py", "propose", "97", "--item", "1", "--feedback", "--by", "04",
                  given="Agreed. Then stop.\n")
        self.assertNotEqual(got.returncode, 0)
        self.assertIn('Refused: "stop"', got.stdout + got.stderr)

    def test_a_proposals_why_is_refused(self):
        got = run("clarify-page.py", "propose", "97", "--item", "1", "--agree", "--by", "04",
                  "--why", "Then halt.")
        self.assertNotEqual(got.returncode, 0)
        self.assertIn('Refused: "halt"', got.stdout + got.stderr)

    def test_a_browser_blurb_is_refused_but_its_rules_pass(self):
        got = run("blurb.py", "97", "browser", given="Open example.com, then stop.\n")
        self.assertEqual(got.returncode, 1)
        self.assertIn('Refused: "stop"', got.stderr)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=1)
