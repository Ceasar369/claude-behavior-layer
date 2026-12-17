#!/usr/bin/env python3
"""Reason: a ruled flow. Check mission-close.py frees a mission's seat only once each of its lines holds."""

import contextlib
import importlib.util
import io
import os
import shutil
import tempfile
import unittest
from unittest.mock import Mock, patch

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location("mission_close", os.path.join(HERE, "mission-close.py"))
TOOL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(TOOL)


class Judged(unittest.TestCase):
    """What follows a line's arrow, as real missions wrote it, against what its command printed."""

    def test_each_wording_holds_on_its_output_and_no_other(self):
        rule = 'one line for each flow, "decisions hold the writing rule.", and no other line'
        for expects, out, code, holds in (
                ("nothing", "", 1, True), ("nothing", "a.md\n", 0, False),
                ("that file with 0 fail", "a.test.ts · 3 pass · 0 fail · 1s\n", 0, True),
                ("each file with 0 fail", "a.test.ts · 3 pass · 0 fail\nb.test.ts · 1 pass · 2 fail\n", 1, False),
                ("each file with 0 fail", "nothing ran\n", 0, False),
                # grep exits 1 on a count of 0; a run that crashed exits 1 too.
                ("that file with 0 fail, then `0`", "a.test.ts · 6 pass · 0 fail\n0\n", 1, True),
                ("that file with 0 fail, then `0`", "a.test.ts · 6 pass · 0 fail\n2\n", 0, False),
                ("each file with 0 fail", "a.test.ts · 6 pass · 0 fail\nit crashed\n", 1, False),
                ("`clean`, last", "Checked 9 files.\nclean\n", 0, True), ("`clean`, last", "Checked 9 files.\n", 1, False),
                ("`1`, or `0` when your report says no migration was needed", "0\n", 1, True),
                ("`1` or more", "7\n", 0, True), ("`1` or more", "0\n", 1, False),
                ("five numbers above 0", "1\n2\n1\n", 0, True), ("a number above 0", "", 1, False),
                (rule, "Flow 18: 13 decisions hold the writing rule.\n", 0, True),
                (rule, "Flow 18: 13 decisions hold the writing rule.\nFlow 22: line 3 is long\n", 0, False),
                ("its script and its results", "results.txt\nwalk.sh\n", 0, True),
                ("the two screens look alike", "ok\n", 0, None)):
            self.assertIs(TOOL.judged(expects, out, code), holds, (expects, out))

    def test_a_command_is_proven_whole_only_when_each_piece_is(self):
        class Proven:
            def verdict(path, nn, runs, held, changed):
                return path == "code/m/backend/src/a.test.ts", ""

            def check_verdict(kind, folder, runs, held):
                return folder == "code/m/backend", ""
        runs = {"all": [], "mine": [], "lanes": [], "changed": lambda test: None}
        test = "node ../../host/test-limit.ts node src/run/test.ts"
        for command, proven in (
                (f"cd code/m/backend && pnpm typecheck && pnpm lint && {test} src/a.test.ts", True),
                ("cd code/m/backend && pnpm lint && echo clean", True),
                (f"cd code/m/backend && set -a && . ./.env.example && set +a && {test} src/a.test.ts", True),
                ("cd code/m/backend && pnpm lint && cd ../frontend && pnpm lint", False),
                (f"cd code/m/backend && {test} src/a.test.ts src/b.test.ts", False),
                (f"cd code/m/backend && SEARCH_ENABLED=on {test} src/a.test.ts", False),
                ("grep -c x code/m/a.ts", False)):
            self.assertEqual(TOOL.proven_whole(command, "11", Proven, runs), proven, command)

    # Guards: finished missions run again for 20 minutes, since a neighbour always wrote in the folder they read.
    def test_only_a_file_the_session_wrote_voids_its_pass(self):
        at = {"code/m/mine.ts": 50, "code/m/theirs.ts": 90, "code/m/mine.test.ts": 70}
        with patch.object(TOOL.subprocess, "run", return_value=Mock(stdout="\0".join(at))), \
                patch.object(TOOL.os.path, "isfile", lambda p: True), patch.object(TOOL.registry, "entries", dict), \
                patch.object(TOOL.os.path, "getmtime", lambda p: at[os.path.relpath(p, TOOL.registry.ROOT)]), \
                patch.multiple(TOOL.transcripts, noted=lambda r: [], writers=lambda files, *a: {f for f in files if "mine" in f}):
            changed = TOOL.own_changes("11")
        for test, path, newest in (("a", "code/m/", (50, "code/m/mine.ts")), ("a", "code/m/theirs.ts", (0.0, "")),
                                   ("code/m/mine.test.ts", "code/m/", (70, "code/m/mine.test.ts"))):
            self.assertEqual(changed(test)([path]), newest)

    # Guards: a test file named spec read as a command that writes, so its mission never closed itself.
    def test_a_file_named_spec_is_no_command_that_writes(self):
        for command, writes in (("node src/run/test.ts src/run/spec.test.ts", False), ("pnpm spec --check", False),
                                ("grep -c x src/run/spec.ts", False), ("pnpm spec", True), ("pnpm -s spec", True),
                                ("node src/run/spec.ts", True), ("pnpm -s build", True)):
            self.assertEqual(bool(TOOL.WRITES.search(command)), writes, command)


class Close(unittest.TestCase):
    """One mission of a handed plan, AA: its lead on seat 10, its builder on seat 11."""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="mission-close-")
        self.addCleanup(shutil.rmtree, self.root, True)
        work = os.path.join(self.root, ".claude", "state", "sessions")
        self.held = {"10": {"title": "10-lead"}, "11": {"title": "11-aa-first"}}
        for path, text in (("11/report.md", "Done.\n"), ("10/missions/AA-first.md", "# AA\n")):
            os.makedirs(os.path.dirname(os.path.join(work, path)), exist_ok=True)
            with open(os.path.join(work, path), "w") as f:
                f.write(text)
        self.report = os.path.join(work, "11", "report.md")
        self.objectives = os.path.join(work, "10", "missions", "AA-objectives.md")
        self.answer = os.path.join(work, "10", "answers", "AA.md")
        self.kept = []
        self.driving = {"state": "running"}
        proven = type("Proven", (), {"kept_runs": staticmethod(list), "runs_of": staticmethod(lambda nn: []),
                                     "lanes": staticmethod(list), "verdict": staticmethod(lambda *a: (False, "")),
                                     "check_verdict": staticmethod(lambda *a: (False, ""))})
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        for target, name, value in (
                (TOOL.registry, "ROOT", self.root), (TOOL.registry, "WORK", work),
                (TOOL.registry, "entries", lambda: self.held), (TOOL.plans, "owners", lambda held: {"11": ("10", "AA")}),
                (TOOL.drive, "read", lambda nn: self.driving), (TOOL.successor, "launched", lambda nn: []),
                (TOOL.drive, "keep", lambda *a: self.kept.append(a)), (TOOL.page, "tool", lambda name: proven)):
            stack.enter_context(patch.object(target, name, value))

    def said(self, *lines: tuple) -> tuple:
        """What closing prints, and its exit, over objectives each a (mark, command, expects)."""
        with open(self.objectives, "w") as f:
            f.write("# AA · objectives\n" + "".join(
                f"\n- [{mark}] Line {i}.\n  Run: `{command}` → {expects}\n  Shown: `x`\n"
                for i, (mark, command, expects) in enumerate(lines)))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = TOOL.close("11")
        return out.getvalue(), code

    # Guards: a builder waiting on its lead's check for half its mission, its proofs already green.
    def test_a_mission_closes_itself_only_once_every_line_holds(self):
        good, bad = ("x", "echo clean; ls .claude", "`clean`"), ("x", "echo dirty", "`clean`")
        for lines, words in (((good, (" ", "echo clean", "`clean`")), "Not marked yet: Line 1."),
                             ((good, bad), "red · run again, it printed: dirty"),
                             ((good, ("x", "echo 1", "what my eyes judge")), "its lead's · no tool reads what it expects"),
                             ((good, ("x", "echo a > made.txt", "nothing")), "its lead's · its command may write")):
            said, code = self.said(*lines)
            self.assertIn(words, said)
            self.assertEqual((code, self.kept, os.path.exists(self.answer)), (1, [], False), said)
        self.assertFalse(os.path.exists(os.path.join(self.root, "made.txt")))
        said, code = self.said(good, ("x", "grep -c nothing .claude/state/sessions/11/report.md 2>/dev/null", "`0`"))
        self.assertEqual(code, 0, said)
        self.assertIn("Call the Skill tool with `9-stop` now", said)
        self.assertEqual(self.kept, [("10", "AA", "11")])
        with open(self.answer) as f:
            # needs.py reads a checked mission by this opening.
            self.assertTrue(f.readline().startswith("# Holds: its own proofs pass"))

    def test_a_plan_never_handed_or_a_missing_report_stops_the_old_way(self):
        line = ("x", "echo clean", "`clean`")
        self.driving = {}
        self.assertIn("stop on my word", self.said(line)[0])
        self.driving = {"state": "running"}
        os.remove(self.report)
        self.assertIn("Run `/session-report` first", self.said(line)[0])
        self.assertFalse(os.path.exists(self.answer))


if __name__ == "__main__":
    unittest.main()
