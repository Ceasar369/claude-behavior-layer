#!/usr/bin/env python3
"""Reason: a ruled flow. Check almanac-answers.py: the answers on the almanac branch, listed until folded."""

import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("almanac_answers", os.path.join(HERE, "almanac-answers.py"))
answers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(answers)

FIRST = """# Answers, 8 December

## Flow 48 · point 14
Hold the Return until the full check.

More words.

## Flow 48 · opinion

The page reads well.
"""

SECOND = """## Flow 140 point 11
The draft stays private.
"""


def git(cwd: str, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


class AlmanacAnswers(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        root = self.dir.name
        self.remote = os.path.join(root, "remote.git")
        git(root, "init", "-q", "--bare", "-b", "work", self.remote)
        self.ours = os.path.join(root, "ours")
        git(root, "clone", "-q", self.remote, self.ours)
        for key, value in (("user.name", "Test"), ("user.email", "test@example.com")):
            git(self.ours, "config", key, value)
        answers.ROOT = self.ours
        answers.STATE = os.path.join(root, "state", "folded.json")
        # The count it keeps for 1100, never written into my real state.
        self.kept = []
        answers.keep = self.kept.append

    def tearDown(self):
        self.dir.cleanup()

    def publish(self, files: dict[str, str]):
        """Pushes the almanac branch, holding these files, from a clone of its own."""
        other = os.path.join(self.dir.name, "other")
        if not os.path.isdir(other):
            git(self.dir.name, "clone", "-q", self.remote, other)
            git(other, "checkout", "-q", "--orphan", "almanac")
        for name, words in files.items():
            os.makedirs(os.path.dirname(os.path.join(other, name)), exist_ok=True)
            with open(os.path.join(other, name), "w") as f:
                f.write(words)
        git(other, "add", "-A")
        git(other, "-c", "user.name=T", "-c", "user.email=t@example.com", "commit", "-qm", "publish")
        git(other, "push", "-q", "origin", "almanac")

    def run_tool(self, *argv: str) -> tuple[int, str]:
        out = io.StringIO()
        with redirect_stdout(out):
            try:
                code = answers.main(list(argv))
            except SystemExit as stop:
                return 1, str(stop.code)
        return code, out.getvalue()

    # Guards: an answer of my co-founder's missing from the list: each answer with its file and
    # first line, a heading in neither shape listed as such, a walk's answer read in its shape
    # (once listed as an unread shape), and a failed fetch stopping, never listing a stale copy.
    def test_lists_each_answer_until_a_fetch_fails(self):
        self.publish({"README.md": "# The flow almanac\n"})
        code, said = self.run_tool("list")
        self.assertEqual(code, 0)
        self.assertIn("No answer waits", said)

        self.publish({"answers/2026-12-08.md": FIRST})
        code, said = self.run_tool("list")
        self.assertEqual(code, 0)
        self.assertIn("answers/2026-12-08.md · ## Flow 48 · point 14 · Hold the Return until the full check.", said)
        self.assertIn("answers/2026-12-08.md · ## Flow 48 · opinion · The page reads well.", said)
        self.assertNotIn("Answers, 8 December", said)

        self.publish({"answers/2026-12-09.md": SECOND})
        _, said = self.run_tool("list")
        self.assertIn("answers/2026-12-09.md · ## Flow 140 point 11 · unread shape · The draft stays private.", said)

        self.publish({"answers/2026-12-09.md": "## Walk 2 · part 3\nYes, it says enough.\n"})
        _, said = self.run_tool("list")
        self.assertIn("answers/2026-12-09.md · ## Walk 2 · part 3 · Yes, it says enough.", said)

        git(self.ours, "remote", "set-url", "origin", os.path.join(self.dir.name, "gone.git"))
        code, said = self.run_tool("list")
        self.assertEqual(code, 1)
        self.assertIn("fetch", said)
        self.assertNotIn("Flow 48", said)

    # Guards: a fold of a heading the branch lacks, or a second fold, changing the record.
    def test_a_folded_answer_is_listed_no_more_and_a_second_fold_changes_nothing(self):
        self.publish({"answers/2026-12-08.md": FIRST})
        code, said = self.run_tool("fold", "answers/2026-12-08.md", "## Flow 9 · point 1")
        self.assertEqual(code, 1)
        self.assertIn("holds no heading", said)
        self.assertFalse(os.path.exists(answers.STATE))
        code, said = self.run_tool("fold", "answers/2026-12-08.md", "## Flow 48 · point 14")
        self.assertEqual(code, 0)
        self.assertIn("Folded", said)
        with open(answers.STATE) as f:
            kept = f.read()
        self.run_tool("fold", "answers/2026-12-08.md", "Flow 48 · point 14")
        with open(answers.STATE) as f:
            self.assertEqual(f.read(), kept)
        _, said = self.run_tool("list")
        self.assertNotIn("point 14", said)
        self.assertIn("## Flow 48 · opinion", said)
        self.run_tool("fold", "answers/2026-12-08.md", "## Flow 48 · opinion")
        _, said = self.run_tool("list")
        self.assertIn("No answer waits", said)


if __name__ == "__main__":
    unittest.main(verbosity=2)
