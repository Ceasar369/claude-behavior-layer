#!/usr/bin/env python3
"""Check tool-tests.py says red when a test file it ran failed.

Each test copies the tool into a made-up project of its own, with made-up
tools, hooks, lib modules and tests, and runs it there.

  python3 .claude/tools/tool-tests-test.py [-v]
"""

import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "tool-tests.py")

# A test's head, as this project's tests open: lib/ put first on the path.
HEAD = """import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
"""


class Project:
    """A made-up project: FILES, by path under .claude/, and the tool beside them."""

    def __init__(self, files: dict):
        self.root = tempfile.mkdtemp(prefix="tool-tests-")
        for path, text in {**files, "tools/tool-tests.py": None}.items():
            full = os.path.join(self.root, ".claude", path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            if text is None:
                shutil.copy(TOOL, full)
            else:
                with open(full, "w") as f:
                    f.write(textwrap.dedent(text))

    def argv(self, *argv) -> list:
        return [sys.executable, os.path.join(self.root, ".claude", "tools", "tool-tests.py"), *argv]

    def env(self) -> dict:
        """The made-up project's own turn: this test file already holds the Mac's."""
        return {**os.environ, "TOOL_TESTS_TURN": os.path.join(self.root, "turn")}

    def call(self, *argv) -> subprocess.CompletedProcess:
        return subprocess.run(self.argv(*argv), capture_output=True, text=True, cwd=self.root, timeout=120,
                              env=self.env())

    def gone(self):
        shutil.rmtree(self.root, ignore_errors=True)


class ToolTests(unittest.TestCase):
    def project(self, files: dict) -> Project:
        p = Project(files)
        self.addCleanup(p.gone)
        return p

    # Guards: a failed test file reading green, so a broken guard passes unseen
    def test_run_runs_each_picked_file_and_says_each_verdict_then_the_whole(self):
        p = self.project({"tools/green.py": "X = 1\n", "tools/green-test.py": "import sys\nsys.exit(0)\n",
                          "tools/red.py": "X = 1\n",
                          "tools/red-test.py": "import sys\nprint('the red line')\nsys.exit(1)\n",
                          "tools/apart-test.py": HEAD + "sys.exit(1)\n"})
        r = p.call("run", ".claude/tools/green.py", ".claude/tools/red.py")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        said = r.stdout.splitlines()
        self.assertTrue(any(line.startswith("green .claude/tools/green-test.py") for line in said), r.stdout)
        self.assertTrue(any(line.startswith("red   .claude/tools/red-test.py") for line in said), r.stdout)
        self.assertIn("the red line", r.stdout)
        self.assertNotIn("apart-test.py", r.stdout)
        self.assertEqual(said[-1], "RED: 1 of 2 test files.")


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], *sys.argv[1:]], verbosity=2)
