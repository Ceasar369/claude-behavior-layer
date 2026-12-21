#!/usr/bin/env python3
"""Check tool-tests.py says red when a test file it ran failed, in a made-up project of its own."""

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
        env = {**os.environ, "TOOL_TESTS_TURN": os.path.join(self.root, "turn")}
        env.pop("TEST_LIMIT_FIRST", None)
        return env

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

    # Guards: a test file still green on unchanged tools run again, or a red one handed back unrun.
    def test_a_file_a_green_run_still_proves_answers_unrun_unless_asked_again_or_pushed(self):
        ran = "open(os.path.join(os.path.dirname(HERE), 'ran'), 'a').write('x')\n"
        p = self.project({
            "tools/green-test.py": HEAD + ran,
            "tools/red-test.py": HEAD + "sys.exit(1)\n",
            # The judge, as proven.py green prints: only the green file is proven.
            "tools/proven.py": """\
                import sys
                for f in sys.argv[2:]:
                    print(f"proven · {f} · green at 14:28, by session 21, and nothing it reads changed since"
                          if f.endswith("green-test.py") else f"run it · {f} · its newest run, at 14:28, was red")
            """})
        marker = os.path.join(p.root, ".claude", "ran")
        r = p.call("run", ".claude/tools/green-test.py", ".claude/tools/red-test.py")
        self.assertIn("green .claude/tools/green-test.py · not run again: green at 14:28, by session 21, "
                      "and nothing it reads changed since. --again runs it all the same.", r.stdout)
        self.assertTrue(any(line.startswith("red   .claude/tools/red-test.py") for line in r.stdout.splitlines()), r.stdout)
        self.assertFalse(os.path.exists(marker))
        p.call("run", "--again", ".claude/tools/green-test.py")
        self.assertEqual(open(marker).read(), "x")
        r = subprocess.run(p.argv("run", ".claude/tools/green-test.py"), capture_output=True, text=True, cwd=p.root,
                           timeout=120, env={**p.env(), "TEST_LIMIT_FIRST": "push"})
        self.assertNotIn("not run again", r.stdout)
        self.assertEqual(open(marker).read(), "xx")


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0], *sys.argv[1:]], verbosity=2)
