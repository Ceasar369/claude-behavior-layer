#!/usr/bin/env python3
"""Check blurb.py's Muse reader: its pointers, and what it never carries.

  blurb-test.py
"""

import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import blurb  # noqa: E402

# A copy of the layer holds no front door, so a whole Muse blurb runs in the live project alone.
DOORS = all(os.path.isfile(os.path.join(blurb.ROOT, rel)) for _, rel, _ in blurb.POINTERS)


def run(*args: str, given: str = "An ask.") -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, os.path.join(HERE, "blurb.py"), *args], input=given,
                          capture_output=True, text=True, timeout=60)


class Muse(unittest.TestCase):

    @unittest.skipUnless(DOORS, "no front doors in this copy")
    def test_a_muse_blurb_points_on_the_branch_and_carries_no_rule(self):
        with tempfile.TemporaryDirectory() as d, \
                mock.patch.object(blurb.registry, "folder", lambda n: d), \
                mock.patch.object(sys, "argv", ["blurb.py", "97", "muse"]), \
                mock.patch.object(sys, "stdin", io.StringIO("I want to think through the docs welcome page.")), \
                contextlib.redirect_stdout(io.StringIO()) as out:
            blurb.main()
            with open(out.getvalue().split("\n")[0], encoding="utf-8") as f:
                text = f.read()
        self.assertTrue(text.startswith("I want to think through the docs welcome page."))
        self.assertIn(f"Read its `{blurb.project.BRANCH}` branch, never `main`", text)
        self.assertIn("- If I mention the vault, read knowledge/MOC.md.", text)
        # Guards: session 09's brief from Muse, which retold the project to a session holding CLAUDE.md.
        self.assertIn('- If I ask for a session brief, read .claude/rules/talking.md, under "Writing for another reader". '
                      "Write it in the chat itself. A session already holds CLAUDE.md: never retell it.", text)
        for absent in ("=== FILE", "Code word", "AGENTS.md", "Communication"):
            self.assertNotIn(absent, text)

    # Guards: a .env file's secrets pasted into Muse.
    def test_a_muse_blurb_refuses_a_env_file(self):
        got = run("97", "muse", ".env")
        self.assertNotEqual(got.returncode, 0)
        self.assertIn("is a .env file", got.stderr)

    def test_a_browser_blurb_still_carries_no_file(self):
        got = run("97", "browser", "CLAUDE.md")
        self.assertNotEqual(got.returncode, 0)
        self.assertIn("a browser blurb carries no files", got.stderr)


if __name__ == "__main__":
    unittest.main()
