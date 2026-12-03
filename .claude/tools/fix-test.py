#!/usr/bin/env python3
"""Check fix.py's copy takes the layer alone, and that its landing and undo
never overwrite or lose work, on a made-up project of its own, never this one."""

import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("fix_tool_test", os.path.join(HERE, "fix.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

# The made-up project: its layer, then what no copy takes.
LAYER = {".claude/tools/say.py": "print('say')\n", ".claude/hooks/stop.py": "print('stop')\n",
         ".claude/skills/launch/SKILL.md": "# Launch\n", ".claude/settings.json": "{}\n",
         "CLAUDE.md": "# The project\n", "knowledge/0010-playbook/thinking/axioms.md": "# Axioms\n"}
OTHER = {".claude/state/sessions/05/record.json": "{}\n", ".claude/worktrees/old/file.txt": "old\n",
         ".claude/tools/__pycache__/say.pyc": "bytes\n", ".claude/.DS_Store": "finder\n",
         "knowledge/0020-area/notes.md": "# Notes\n", "code/app/app.ts": "export {}\n"}
# What a browser test reads beside the layer: the project's .mcp.json, its Playwright pin.
MCP = {".mcp.json": '{"mcpServers": {"playwright": {"args": ["npx @playwright/mcp@0.0.82"]}}}\n'}


class Project(unittest.TestCase):
    """A made-up project, and session 05's copy beside it."""

    def setUp(self):
        self.top = tempfile.TemporaryDirectory()
        self.addCleanup(self.top.cleanup)
        self.root = os.path.join(self.top.name, "my-project")
        for rel, text in {**LAYER, **OTHER, **MCP}.items():
            path = os.path.join(self.root, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(text)
        p = patch.object(tool, "ROOT", self.root)
        p.start()
        self.addCleanup(p.stop)
        self.copy = os.path.join(self.top.name, "my-project-fix-05")

    def run_tool(self, *argv) -> tuple:
        out, err = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", ["fix.py", *argv]), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            code = tool.main()
        return code, out.getvalue(), err.getvalue()

    def tree(self, root: str) -> dict:
        """Every file under ROOT, by its path from there, with its text."""
        found = {}
        for base, _, names in os.walk(root):
            for n in names:
                with open(os.path.join(base, n)) as f:
                    found[os.path.relpath(os.path.join(base, n), root)] = f.read()
        return found


class FixCopy(Project):
    # Guards: a landing writing over live saved state or code, which no copy may hold.
    def test_a_copy_holds_the_layer_and_its_browser_settings_and_nothing_else(self):
        code, out, err = self.run_tool("copy", "05")
        self.assertEqual(code, 0, err)
        got = self.tree(self.copy)
        got.pop(tool.BASE)
        self.assertEqual(got, {**LAYER, **MCP})

    # Guards: a fix being built in the copy, lost to a second copy over it.
    def test_a_second_copy_is_refused_and_the_first_kept(self):
        self.run_tool("copy", "05")
        say = os.path.join(self.copy, ".claude/tools/say.py")
        with open(say, "w") as f:
            f.write("print('my fix')\n")
        code, out, err = self.run_tool("copy", "05")
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(err, f"Session 05's copy is already there: {self.copy}. Nothing was copied.\n")
        with open(say) as f:
            self.assertEqual(f.read(), "print('my fix')\n")

    # Guards: a copy ended while it still holds a fix not landed, losing that work.
    def test_end_refuses_a_fix_not_landed_then_removes_the_copy(self):
        self.run_tool("copy", "05")
        say = os.path.join(self.copy, ".claude/tools/say.py")
        with open(say, "w") as f:
            f.write("print('my fix')\n")
        code, out, err = self.run_tool("end", "05")
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(err, "Refused: session 05's copy holds a fix not landed, 1 file. "
                              "Land it first: fix.py land 05. Nothing was removed.\n")
        self.assertTrue(os.path.isfile(say))
        with open(say, "w") as f:
            f.write(LAYER[".claude/tools/say.py"])
        code, out, err = self.run_tool("end", "05")
        self.assertEqual(code, 0, err)
        self.assertFalse(os.path.exists(self.copy))
        self.assertEqual(self.run_tool("end", "05")[2],
                         "Session 05 has no copy. Make it first: fix.py copy 05.\n")


TOOL_BEFORE = ('import argparse\nap = argparse.ArgumentParser()\nap.add_argument("verb", choices=("say", "list"))\n'
               'ap.add_argument("--line")\nap.add_argument("--to")\n')
TOOL_BESIDE = TOOL_BEFORE + 'ap.add_argument("--words")\n'


class FixLand(Project):
    """Session 05's fix, built in its copy of the made-up project, then landed."""

    def setUp(self):
        super().setUp()
        self.put(self.root, ".claude/tools/say.py", TOOL_BEFORE)
        self.run_tool("copy", "05")
        self.green = True
        for p in (patch.object(tool, "tested", side_effect=lambda nn, paths: (
                      self.green, ["green .claude/tools/say-test.py · 0 s"] if self.green
                      else ["red   .claude/tools/say-test.py · 0 s"])),
                  patch.object(tool, "running", return_value={})):
            p.start()
            self.addCleanup(p.stop)

    def put(self, root: str, rel: str, text: str) -> None:
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def read(self, root: str, rel: str) -> str:
        with open(os.path.join(root, rel)) as f:
            return f.read()

    def a_fix(self) -> None:
        """One file changed, one added, one removed, in the copy."""
        self.put(self.copy, ".claude/tools/say.py", TOOL_BESIDE)
        self.put(self.copy, ".claude/skills/land/SKILL.md", "# Land\n")
        os.remove(os.path.join(self.copy, ".claude/hooks/stop.py"))

    # Guards: part of a fix silently left out, or a file outside it overwritten or removed.
    def test_land_writes_every_file_of_the_fix_and_no_other(self):
        self.a_fix()
        before = self.tree(self.root)
        code, out, err = self.run_tool("land", "05")
        self.assertEqual(code, 0, err)
        self.assertIn("Session 05's fix successfully landed: 3 files. To take it back: fix.py undo 05.\n", out)
        after = self.tree(self.root)
        after = {r: t for r, t in after.items() if not r.startswith(tool.UNDO)}
        self.assertEqual(after, {**{r: t for r, t in before.items() if r != ".claude/hooks/stop.py"},
                                 ".claude/tools/say.py": TOOL_BESIDE, ".claude/skills/land/SKILL.md": "# Land\n"})

    # Guards: a landing overwriting a new file another session added under the same name.
    def test_a_file_added_live_under_the_same_name_refuses_the_landing(self):
        self.a_fix()
        self.put(self.root, ".claude/skills/land/SKILL.md", "# Another session's skill\n")
        code, out, err = self.run_tool("land", "05")
        self.assertEqual(code, 1)
        self.assertIn("Refused: the live .claude/skills/land/SKILL.md changed since the copy was made.\n", err)
        self.assertEqual(self.read(self.root, ".claude/skills/land/SKILL.md"), "# Another session's skill\n")

    def refused_by(self, nn: str, by: str) -> str:
        """What a landing by NN is told when session BY landed its file first."""
        at = os.stat(os.path.join(self.root, tool.UNDO, by, "landing.json")).st_mtime
        return (f"  Session {by} landed it at {time.strftime('%H:%M:%S', time.localtime(at))}. "
                f"Move your copy aside, make it again with fix.py copy {nn}, put your change back, then land.\n")

    def two_fixes(self) -> None:
        """Sessions 05 and 06 each change say.py, from copies made together."""
        self.run_tool("copy", "06")
        self.put(self.copy, ".claude/tools/say.py", TOOL_BESIDE)
        self.put(tool.home("06"), ".claude/tools/say.py", TOOL_BEFORE + "# session 06's line\n")

    # Guards: the 25 November landing that wrote over one landed while its tests ran.
    def test_a_landing_never_overwrites_a_file_landed_while_its_tests_ran(self):
        # 25 November: 98 landed workstation.py at 20:20:53, inside 95's tests;
        # 95's landing, checked at 20:20:52, wrote over it at 20:21:21.
        self.two_fixes()

        def tested(nn, paths):
            if nn == "06":
                self.assertEqual(self.run_tool("land", "05")[0], 0)
            return True, ["green .claude/tools/say-test.py · 0 s"]
        with patch.object(tool, "tested", side_effect=tested):
            code, out, err = self.run_tool("land", "06")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("Refused: the live .claude/tools/say.py changed since the copy was made.\n"
                      + self.refused_by("06", "05"), err)
        self.assertEqual(self.read(self.root, ".claude/tools/say.py"), TOOL_BESIDE)
        self.assertFalse(os.path.exists(os.path.join(self.root, tool.UNDO, "06")))

    # Guards: two landings writing at once, one silently overwriting the other.
    def test_two_landings_started_together_never_both_write(self):
        self.two_fixes()
        replace, said = os.replace, {}

        def other():
            # Called, never run as main: two threads cannot share one redirected stdout.
            try:
                said["06"] = (0, "\n".join(tool.land("06")))
            except RuntimeError as e:
                said["06"] = (1, str(e))

        def first_write(src, dst):
            # Session 06 lands while 05 writes: both passed their checks.
            os.replace = replace
            beside = threading.Thread(target=other)
            beside.start()
            beside.join(0.5)
            replace(src, dst)
            said["beside"] = beside
        with patch.object(os, "replace", side_effect=first_write):
            said["05"] = self.run_tool("land", "05")
        said["beside"].join()
        self.assertEqual(said["05"][0], 0, said["05"][2])
        code, err = said["06"]
        self.assertEqual(code, 1, err)
        self.assertIn("Refused: the live .claude/tools/say.py changed since the copy was made.\n"
                      + self.refused_by("06", "05"), err)
        self.assertEqual(self.read(self.root, ".claude/tools/say.py"), TOOL_BESIDE)

    # Guards: a fix with red tests landing on the live layer.
    def test_red_tests_refuse_the_landing(self):
        self.a_fix()
        self.green = False
        before = self.tree(self.root)
        code, out, err = self.run_tool("land", "05")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("Refused: the copy's tests are not green.\n", err)
        self.assertEqual(self.tree(self.root), before)

    # Guards: files landed with no record, so what they replaced is lost.
    def test_a_landing_that_crashes_midway_keeps_its_record(self):
        self.a_fix()
        before = self.tree(self.root)
        replace = os.replace

        def crash(src, dst):
            if dst.endswith("SKILL.md"):
                raise OSError("the disk is full")
            replace(src, dst)
        with patch.object(os, "replace", side_effect=crash), self.assertRaises(OSError):
            self.run_tool("land", "05")
        with open(os.path.join(self.root, tool.UNDO, "05", "landing.json")) as f:
            was = json.load(f)
        self.assertEqual((was["changed"], was["added"], was["removed"]),
                         ([".claude/tools/say.py"], [".claude/skills/land/SKILL.md"], [".claude/hooks/stop.py"]))
        # The record is what undo takes back from: every file as it was, no leftover.
        code, out, err = self.run_tool("undo", "05")
        self.assertEqual(code, 0, err)
        self.assertEqual(self.tree(self.root), before)

    # Guards: an undo overwriting a change made since the landing.
    def test_undo_refuses_once_a_landed_file_changed(self):
        self.a_fix()
        self.run_tool("land", "05")
        self.put(self.root, ".claude/tools/say.py", TOOL_BESIDE + "# a later edit\n")
        code, out, err = self.run_tool("undo", "05")
        self.assertEqual((code, out), (1, ""))
        self.assertEqual(err, "Refused: .claude/tools/say.py changed since it landed. Nothing was taken back.\n")


# say.py's own test, in the made-up project: it logs each run, and fails on a broken say.py.
SAY_TEST = """import os, sys
here = os.path.dirname(os.path.abspath(__file__))
with open(os.environ["SAY_RUNS"], "a") as f:
    f.write("run\\n")
sys.exit("broken" in open(os.path.join(here, "say.py")).read())
"""


class FixGreen(Project):
    """check and land in a copy, its tests run by this project's real tool-tests.py."""

    def setUp(self):
        super().setUp()
        with open(os.path.join(HERE, "tool-tests.py")) as f:
            runner = f.read()
        for rel, text in ((".claude/tools/tool-tests.py", runner), (".claude/tools/say-test.py", SAY_TEST)):
            with open(os.path.join(self.root, rel), "w") as f:
                f.write(text)
        self.runs = os.path.join(self.top.name, "runs")
        # A turn of its own: this test file already holds the Mac's.
        for p in (patch.dict(os.environ, {"SAY_RUNS": self.runs,
                                          "TOOL_TESTS_TURN": os.path.join(self.top.name, "turn")}),
                  patch.object(tool, "running", return_value={})):
            p.start()
            self.addCleanup(p.stop)
        self.run_tool("copy", "05")

    def write(self, rel: str, text: str) -> None:
        with open(os.path.join(self.copy, rel), "w") as f:
            f.write(text)

    def ran(self) -> int:
        with open(self.runs) as f:
            return len(f.readlines())

    # Guards: a changed file's test skipped on an old green, so a broken fix lands unseen.
    def test_a_test_runs_again_only_once_a_file_it_covers_changed(self):
        self.write(".claude/tools/say.py", "print('said')\n")
        self.run_tool("check", "05")
        self.assertEqual(self.ran(), 1)
        self.write(".claude/tools/say-test.py", SAY_TEST + "# a line\n")
        self.run_tool("check", "05")
        self.assertEqual(self.ran(), 2, "its own file changed")
        code, out, err = self.run_tool("check", "05")
        self.assertEqual(self.ran(), 2, "nothing changed since its green")
        self.assertIn("Nothing refuses it.", out)
        self.write(".claude/tools/say.py", "print('broken')\n")
        code, out, err = self.run_tool("land", "05")
        self.assertEqual((code, self.ran()), (1, 3), out + err)
        self.assertIn("Refused: the copy's tests are not green.\n", err)
        code, out, err = self.run_tool("land", "05")
        self.assertEqual((code, self.ran()), (1, 4), "a red is no green")


if __name__ == "__main__":
    unittest.main()
