#!/usr/bin/env python3
"""Check lib/ending.py's refusal of stopping words, and the tools that send words through it."""

import os
import re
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

    # Guards: "Then stop" ending a session, and its document going with its folder.
    # A stopping word said of its reader, or alone as an order, is refused; the two commands and everything else pass, and the
    # refusal names the word and what to write.
    def test_a_stopping_word_is_refused_and_the_two_commands_pass(self):
        self.assertEqual(ending.refused("5. Then stop, and bring me no further wave."), ["stop"])
        for words, found in (("Halt and ask me.", ["Halt"]), ("Stop.", ["Stop"]),
                             ("Stop yourself once done.", ["Stop"]), ("Write it, then pause.", ["pause"]),
                             ("Pause your session.", ["Pause"]), ("Then shut down now.", ["shut down"]),
                             ("Kill sessions 3 and 4.", ["Kill"]), ("Quit now.", ["Quit"]),
                             ("Then exit.", ["exit"]), ("Close yourself once done.", ["Close yourself"]),
                             ("End your session.", ["End your session"]),
                             ("Then end your turn.", ["end your turn"]), ("Write it, then end.", ["then end"])):
            self.assertEqual(ending.refused(words), found, words)
        for words in ("Type `/9-stop` in session 20.", "/9-stop now", "/9-stop 22 23",
                      "Stay idle.", "Its lint printed exit 0, then exit code 1.", "Close wave 2 once agreed.",
                      "Each end state and its proof.", "The walk is done at the project's end.",
                      "Session 18 ends the drive.", "The `ports.stop()` call frees it.",
                      # Session 05's brief was refused for its first line: said of a tool, a drive,
                      # a check or a wave, a stopping word passes.
                      "follow.py stops demanding my quoted words", "`follow.py` stops demanding my quoted words.",
                      "Pause the drive.", "pause the drive", "The check stopped at item 3.",
                      "Halt wave 2 until I rule.", "Its watcher kills the stale wait."):
            self.assertEqual(ending.refused(words), [], words)
        said = ending.refusal(["stop"])
        for part in ('"stop"', "`/9-stop`", '"Stay idle."'):
            self.assertIn(part, said)

    # Guards: item 76: a helper quoting log-in.js's "Stop: Chrome filled no password" through
    # panes.py say was refused at the moment it had to report. Each return reports a block.
    def test_every_log_in_return_passes(self):
        with open(os.path.join(os.path.dirname(HERE), "skills", "session-chrome", "log-in.js"), encoding="utf-8") as f:
            said = re.findall(r"[`']([A-Z][a-z]+(?: [a-z]+)?:.*?)[`'](?=;| :)", f.read())
        self.assertEqual(len(said), 6, said)
        for words in said:
            self.assertEqual(ending.refused(words), [], words)


class Tools(unittest.TestCase):
    """Each tool refuses before it types, posts or writes anything."""

    # Guards: a stopping word reaching a pane or a wave: a typed line, a proposed
    # feedback, a proposal's why.
    def test_each_tool_refuses_a_stopping_word(self):
        got = run("panes.py", "say", "--to", "NOPANE", "--line", "Then stop.")
        self.assertEqual(got.returncode, 1)
        self.assertIn('Refused: "stop"', got.stderr)
        got = run("clarify-page.py", "propose", "97", "--item", "1", "--feedback", "--by", "04",
                  given="Agreed. Then stop.\n")
        self.assertNotEqual(got.returncode, 0)
        self.assertIn('Refused: "stop"', got.stdout + got.stderr)
        got = run("clarify-page.py", "propose", "97", "--item", "1", "--agree", "--by", "04",
                  "--why", "Then halt.")
        self.assertNotEqual(got.returncode, 0)
        self.assertIn('Refused: "halt"', got.stdout + got.stderr)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=1)
