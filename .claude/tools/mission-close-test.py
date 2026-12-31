#!/usr/bin/env python3
"""Reason: a ruled flow. Check mission-close.py frees a mission's seat only once each of its lines holds."""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

HERE = os.path.dirname(os.path.abspath(__file__))


def loaded(name: str, *path: str):
    """The program at PATH, loaded as a module NAME."""
    spec = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(HERE), *path))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


TOOL = loaded("mission_close", "tools", "mission-close.py")
STOP = loaded("stop_hook", "hooks", "9-stop.py")
UNWATCHED = loaded("unwatched_hook", "hooks", "unwatched.py")
WAIT = loaded("transcript_tool", "tools", "transcript.py")
import launch  # noqa: E402
# page.tool itself, before a test stands in for it.
LOADS = TOOL.page.tool


def check(kind: str, at: int, how: str = "passed") -> dict:
    """One kept run of package m's type or style check, begun AT."""
    return {"group": "checks", "name": f"{kind}, code/m/backend", "kind": how, "at": at}


def ran(test: str, at: int, how: str = "passed") -> dict:
    """One kept run of the file TEST, begun AT."""
    return {"group": "files", "name": test, "ran": [test], "kind": how, "at": at}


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

    # Guards: missions whose tests passed read red, since every line printed had to be a bare number.
    def test_one_pass_or_more_reads_the_total_line(self):
        one = "src/a.test.ts · 1 pass · 0 fail · 5.8s\ntotal · 1 tests · 1 pass · 0 fail · 5.8s\n"
        none = "src/a.test.ts · 0 pass · 0 fail · 0.1s\ntotal · 0 tests · 0 pass · 0 fail · 0.1s\n"
        for expects in ("its total line reads `1 pass` or more, and `0 fail`", "its total line reads `0 fail`, and at least `1 pass`"):
            for out, code, holds in ((one, 0, True), (one.replace("1 pass", "3 pass"), 0, True), (none, 0, False),
                                     (one.replace("0 fail", "1 fail"), 1, False), ("", 1, False)):
                self.assertIs(TOOL.judged(expects, out, code), holds, (expects, out))
        skips = "its total line reads `0 fail`, and skipped 0: the reporter prints a skipped count only above 0"
        self.assertIs(TOOL.judged(skips, one, 0), True)
        self.assertIs(TOOL.judged(skips, one.replace(" · 5.8s", " · 2 skipped · 5.8s"), 0), False)

    # Guards: each line below held, and read red or unread, in a finished mission's own close.
    def test_each_line_past_closes_misread_is_read(self):
        passed = "a.test.ts · 4 pass · 0 fail · 0.4s\ntotal · 4 tests · 4 pass · 0 fail · 0.5s\n"
        waits = "test-limit: session 53, in code/m/backend waits for the run that asked before it.\n"
        locked = "`renamed-draft`, then `locked in`"
        for expects, out, code, holds in (
                ("`1` or more", waits + "2\n", 0, True), ("`1` or more", waits + "0\n", 1, False),
                ("`1` or more", "grep: gone.md: No such file or directory\nb.md:3\n", 2, False),
                ("a line ending in 0 fail, then `1` or more", passed + "2\n", 0, True),
                ("a line ending in 0 fail, then `1` or more", passed + "0\n", 1, False),
                ("`1` or more, then a line ending in 0 fail", "1\n" + waits + passed, 0, True),
                ("`1` or more, then `1` or more", "43\n4\n", 0, True), ("`1` or more, then `1` or more", "43\n", 1, False),
                ("`0`, then `5` or more", "0\n11\n", 0, True), ("`0`, then `5` or more", "2\n11\n", 0, False),
                ("`0`, then at least `6`", "0\n6\n", 0, True), ("`0`, then at least `6`", "0\n4\n", 0, False),
                ("`0`, then `0`", "0\n0\n", 1, True), ("`0`, then `0`", "0\n3\n", 0, False),
                ("`0`, then `0`", "0\n0\n3\n", 0, None),
                ("two lines, each ending in `1` or more", "pages/a.md:1\npages/es/a.md:1\n", 0, True),
                ("two lines, each ending in `1` or more", "pages/a.md:1\npages/es/a.md:0\n", 0, False),
                ("`1` or more, then two lines each ending in `1` or more", "1\na.md:5\nb.md:5\n", 0, True),
                ("`total · 4 tests · 4 pass · 0 fail` and a time", passed, 0, True),
                ("`total · 5 tests · 5 pass · 0 fail` and a time", passed, 0, False),
                (locked, "1400 · renamed-draft · locked in g1/v1, so 1100 shows no tab · up\n", 0, True),
                (locked, "1400 · renamed-draft · not locked in · up\n", 0, False),
                ("`hold the writing rule`, then `1`", "Flow 58: 4 decisions hold the writing rule.\n1\n", 0, True),
                ("its last line reads `walked 10 · faults 0`", "walk 1\nwalked 10 · faults 0\n", 0, True),
                ("its last line reads `walked 10 · faults 0`", "walked 10 · faults 0\nwalked 9 · faults 1\n", 0, False),
                ("no line naming an error", "Checked 142 files in 1588ms. No fixes applied.\n", 0, True),
                ("no line naming an error", "a.ts:3 error TS2322\n", 1, False),
                ("no line naming an error", "Found 2 errors.\n", 0, None),
                ("no line naming a stale file", "Every spec is up to date.\n", 0, True),
                ("no line naming a stale file", "openapi.json is out of date. Run pnpm spec.\n", 1, False)):
            self.assertIs(TOOL.judged(expects, out, code), holds, (expects, out))

    # Guards: a command cut at a backtick of its own, then run as what was left of it.
    def test_a_command_is_taken_whole_or_left_to_the_lead(self):
        self.assertEqual(TOOL.parts(r'  Run: `grep -F "\`$(basename b)/\`" a.md` → one line'),
                         (r'grep -F "\`$(basename b)/\`" a.md', "one line"))
        with patch.object(TOOL, "ran", side_effect=AssertionError("ran a cut command")):
            self.assertEqual(TOOL.line("  Run: `grep -vc 'Part: `code/' a.md` → `0`", "11", None, {})[0], "its lead's")

    def test_a_command_is_proven_whole_only_when_each_piece_is(self):
        class Proven:
            def verdict(path, nn, runs, held, changed):
                return path == "code/m/backend/src/a.test.ts", ""

            def check_verdict(kind, folder, runs, held):
                return folder == "code/m/backend", ""
        runs = {"all": [], "mine": [], "lanes": [], "changed": lambda test: None}
        test = "node ../../checks/test-limit.ts node src/run/test.ts"
        for command, proven in (
                (f"cd code/m/backend && pnpm typecheck && pnpm lint && {test} src/a.test.ts", True),
                ("cd code/m/backend && pnpm lint && echo clean", True),
                (f"cd code/m/backend && set -a && . ./.env.example && set +a && {test} src/a.test.ts", True),
                (f"cd {TOOL.registry.ROOT}/code/m/backend && pnpm -s lint && {test} src/a.test.ts", True),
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
            changed = TOOL.own_changes(TOOL.wrote("11"))
        for test, path, newest in (("a", "code/m/", (50, "code/m/mine.ts")), ("a", "code/m/theirs.ts", (0.0, "")),
                                   ("code/m/mine.test.ts", "code/m/", (70, "code/m/mine.test.ts"))):
            self.assertEqual(changed(test)([path]), newest)

    # Guards: a test file named spec read as a command that writes, so its mission never closed itself.
    def test_a_file_named_spec_is_no_command_that_writes(self):
        for command, writes in (("node src/run/test.ts src/run/spec.test.ts", False), ("pnpm spec --check", False),
                                ("grep -c x src/run/spec.ts", False), ("pnpm spec", True), ("pnpm -s spec", True),
                                ("node src/run/spec.ts", True), ("pnpm -s build", True),
                                # A > inside quotes compares, unless a shell runs the quoted words.
                                ("jq -r '.data|length>0' list.json 2>/dev/null", False), ("echo 'a' > b.txt", True),
                                ("bash -c 'echo a > b.txt'", True), ('echo "$(echo a > b.txt)"', True)):
            self.assertEqual(TOOL.writes(command), writes, command)


class Close(unittest.TestCase):
    """One mission of a handed plan, AA: its lead on seat 10, its builder on seat 11."""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="mission-close-")
        self.addCleanup(shutil.rmtree, self.root, True)
        work = os.path.join(self.root, ".claude", "state", "sessions")
        self.held = {"10": {"title": "10-lead"}, "11": {"title": "11-aa-first"}}
        for path, text in (("11/findings.md", "- The docs name a dead call.\n"), ("10/missions/AA-first.md", "# AA\n")):
            os.makedirs(os.path.dirname(os.path.join(work, path)), exist_ok=True)
            with open(os.path.join(work, path), "w") as f:
                f.write(text)
        self.own = os.path.join(work, "11", "report.md")
        self.report = os.path.join(work, "10", "reports", "AA", "report.md")
        self.objectives = os.path.join(work, "10", "missions", "AA-objectives.md")
        self.answer = os.path.join(work, "10", "answers", "AA.md")
        self.kept = []
        self.driving = {"state": "running"}
        proven = type("Proven", (), {"kept_runs": staticmethod(list), "runs_of": staticmethod(lambda nn: []),
                                     "lanes": staticmethod(list), "verdict": staticmethod(lambda *a: (False, "")),
                                     "check_verdict": staticmethod(lambda *a: (False, "")),
                                     "package": staticmethod(lambda f: "")})
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        for target, name, value in (
                (TOOL.registry, "ROOT", self.root), (TOOL.registry, "WORK", work),
                (TOOL.registry, "entries", lambda: self.held), (TOOL.plans, "owners", lambda held: {"11": ("10", "AA")}),
                (TOOL, "wrote", lambda nn: {"code/m/a.ts": 50.0, "code/m/old.ts": 0.0}),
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
        said, code = self.said(good, ("x", "grep -c nothing .claude/state/sessions/11/findings.md 2>/dev/null", "`0`"))
        self.assertEqual(code, 0, said)
        self.assertIn("Call the Skill tool with `9-stop` now", said)
        self.assertEqual(self.kept, [("10", "AA", "11")])
        with open(self.answer) as f:
            # needs.py reads a checked mission by this opening.
            self.assertTrue(f.readline().startswith("# Holds: its own proofs pass"))

    def test_a_plan_never_handed_stops_the_old_way(self):
        self.driving = {}
        self.assertIn("stop on my word", self.said(("x", "echo clean", "`clean`"))[0])
        self.assertFalse(os.path.exists(self.answer))

    def test_the_script_writes_the_report_its_session_did_not(self):
        good = ("x", "echo clean", "`clean`")
        self.said(good, ("x", "echo dirty", "`clean`"))
        self.assertFalse(os.path.exists(self.report))
        self.assertEqual(self.said(good)[1], 0)
        with open(self.report) as f:
            said = f.read()
        for part in ("## Findings\n\n- The docs name a dead call.\n", "- Line 0.\n  Holds, run again: clean\n",
                     "## Files changed\n\n- code/m/a.ts\n- code/m/old.ts · deleted\n"):
            self.assertIn(part, said)
        # A line left to the lead: the report says which, and the turn's end names it.
        said, code = self.said(good, ("x", "echo 1", "what my eyes judge"))
        self.assertIn('"Wait: session 10, my team\'s lead, checks AA. Its report: `.claude/state/sessions/10/reports/AA/report.md`."', said)
        with open(self.report) as f:
            self.assertIn("- Line 1.\n  Its lead's, no tool reads what it expects: 1\n", f.read())

    def test_a_report_its_session_wrote_stands(self):
        with open(self.own, "w") as f:
            f.write("Done.\n")
        self.assertEqual(self.said(("x", "echo clean", "`clean`"))[1], 0)
        self.assertFalse(os.path.exists(self.report))
        self.assertEqual(self.kept, [("10", "AA", "11")])


    def coded(self, files: dict, runs: list, plan: dict | None = None, last: dict | None = None) -> tuple:
        """What closing prints, and its exit, after a session that wrote FILES, each at its time, judged on RUNS by the real proven.py.

        LAST holds the time of its own last write, where another session changed that file after."""
        mine = {f: at or 75 for f, at in files.items() if "theirs" not in f} | (last or {})
        proven, load = LOADS("proven"), LOADS
        for f, at in {"code/m/backend/package.json": 1, **files}.items():
            path = os.path.join(self.root, f)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            if at:
                with open(path, "w") as out:
                    out.write('{"scripts": {"typecheck": "tsc", "lint": "biome"}}' if f.endswith("package.json") else
                              'import "./theirs.ts";' if f.endswith(".test.ts") and any("theirs" in x for x in files) else "")
                os.utime(path, (at, at))
        subprocess.run(["git", "init", "-q", self.root], check=True)
        lane = {"name": "m", "folders": ["m/backend"], "runs": ["code/m/backend/", "code/m/vendors/"]}
        with patch.multiple(proven, ROOT=self.root, kept_runs=lambda: runs, runs_of=lambda nn: [], lanes=lambda: [lane]), \
                patch.object(TOOL.page, "tool", lambda name: proven if name == "proven" else load(name)), \
                patch.object(TOOL, "wrote", lambda nn: {f: at for f, at in files.items() if "theirs" not in f}), \
                patch.object(TOOL.transcripts, "writers", lambda fs, nn, held, start: {f for f in fs if mine[f] > start.timestamp()}), \
                patch.object(TOOL.plans, "plan", lambda nn: plan or {}):
            return self.said(("x", "echo clean", "`clean`"))

    # Guards: 16 of 76 sessions with no tester ended a day with their types or style never green.
    def test_code_closes_only_once_its_types_its_style_and_its_changed_tests_are_green(self):
        test, code = "code/m/backend/src/a.test.ts", "code/m/backend/src/a.ts"
        wrote = {code: 50, test: 60}
        types, style = check("Type check", 70), check("Lint", 70)
        for name, files, runs, owed in (
                ("nothing ran", wrote, [], ["typecheck, code/m/backend · no run", "lint, code/m/backend · no run", f"{test} · no"]),
                ("the test is red", wrote, [types, style, ran(test, 70, "failed")], [f"{test} · its newest run"]),
                ("edited after its run", wrote, [types, style, ran(test, 55)], [f"{test} · {test} changed"]),
                ("its code edited after the types", wrote, [check("Type check", 40), style, ran(test, 70)], ["typecheck, code/m/backend · "]),
                ("red after green, nobody's change", wrote, [types, style, ran(test, 70), ran(test, 80, "failed")], [f"{test} · its newest"]),
                ("its vendors, no package of theirs", {"code/m/vendors/partner.ts": 50, "code/m/backend/tsconfig.json": 1}, [style],
                 ["typecheck, code/m/backend · no run"]),
                ("all green", wrote, [types, style, ran(test, 70)], [])):
            with self.subTest(name):
                said, exit_ = self.coded(files, runs)
                named = [x.removeprefix("not green · ") for x in said.splitlines() if x.startswith("not green · ")]
                self.assertEqual((len(named), exit_), (len(owed), 1 if owed else 0), said)
                for got, words in zip(named, owed):
                    self.assertTrue(got.startswith(words), got)

    def test_another_sessions_later_change_holds_no_close(self):
        test, theirs = "code/m/backend/src/a.test.ts", "code/m/backend/src/theirs.ts"
        runs = [check("Type check", 70), check("Lint", 70), ran(test, 70), check("Type check", 90, "failed"), ran(test, 90, "failed")]
        said, code = self.coded({test: 60, theirs: 80}, runs)
        self.assertEqual(code, 0, said)
        # A file both wrote: its time on disk is the other's.
        for last, closes in ({test: 60}, 0), ({test: 80}, 1):
            said, code = self.coded({test: 80}, runs, last=last)
            self.assertEqual(code, closes, said)

    # Guards: 26 test files of our vendors' adapters, in no lane's folder, could never read green.
    def test_a_vendors_own_test_closes_once_green(self):
        test = "code/m/vendors/partner.test.ts"
        files = {test: 60, "code/m/backend/tsconfig.json": 1}
        for how, closes in (("failed", 1), ("passed", 0)):
            said, code = self.coded(files, [check("Type check", 70), check("Lint", 70), ran(test, 70, how)])
            self.assertEqual(code, closes, said)

    def test_a_file_deleted_after_the_types_were_green_reopens_them(self):
        said, code = self.coded({"code/m/backend/src/a.ts": 0, "code/m/backend/src/theirs.ts": 5}, [check("Type check", 70), check("Lint", 70)])
        self.assertEqual((code, said.count("not green · ")), (1, 2), said)

    def test_a_tester_or_no_code_leaves_the_close_free(self):
        plan = {"stages": [{"missions": [{"id": "AA"}, {"id": "AB", "protocol": TOOL.needs.TESTER, "needs": [{"on": "AA"}]}]}]}
        for files, held in (({"code/m/backend/src/a.test.ts": 60}, plan), ({"knowledge/a.md": 60, ".claude/tools/a.py": 60}, None)):
            said, code = self.coded(files, [], held)
            self.assertEqual((code, "not green" in said), (0, False), said)


class Helper(unittest.TestCase):
    """A helper on no plan, walked whole: launched by seat 10 onto seat 11, its proofs, its stop, its launcher's wait."""

    ASKED = "Build the fix. Done when: its test prints clean · 5 minutes."

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="helper-close-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.work = os.path.join(self.root, ".claude", "state", "sessions")
        self.sids = {"10": "aaaaaaaa-0000-0000-0000-000000000010", "11": "aaaaaaaa-0000-0000-0000-000000000011"}
        for nn, title in (("10", "10-lead"), ("11", "11-fix")):
            os.makedirs(os.path.join(self.work, nn))
            with open(os.path.join(self.work, nn, "record.json"), "w") as f:
                json.dump({"number": nn, "title": title, "session_id": self.sids[nn], "claimed": "2026-10-29T16:00:00",
                           "transcript": os.path.join(self.root, f"{self.sids[nn]}.jsonl")}, f)
            self.turn(nn, "Wait: my test runs.")
        self.report = os.path.join(self.work, "10", "reports", "11-fix", "report.md")
        proven = type("Proven", (), {"kept_runs": staticmethod(list), "runs_of": staticmethod(lambda nn: []),
                                     "lanes": staticmethod(list)})
        live = {sid: {"status": "idle", "pid": 999999, "startedAt": 0} for sid in self.sids.values()}
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        for target, name, value in (
                (TOOL.registry, "ROOT", self.root), (TOOL.registry, "WORK", self.work),
                (TOOL.registry, "entries", self.entries), (TOOL.registry, "claude_records", lambda **k: live),
                (TOOL.registry, "pid_of", lambda *a: 1), (TOOL.plans, "owners", lambda held: {}),
                (TOOL, "wrote", lambda nn: {".claude/tools/a.py": 50.0}), (TOOL.page, "tool", lambda name: proven),
                (TOOL.drive, "keep", lambda *a: []), (launch.advising, "adopt", lambda *a: None),
                (launch.panes, "pane", lambda *a: "p"), (launch.panes, "say", lambda *a, **k: True),
                (launch.time, "sleep", lambda s: None), (WAIT.wake, "waiting", lambda *a: False),
(launch.hear, "until", lambda check, *a, **k: check() or True)):
            stack.enter_context(patch.object(target, name, value))
        self.assertTrue(launch.arrive({"n": "11", "name": "fix", "message": self.ASKED}, "p", "10"))

    def entries(self) -> dict:
        """Each seat's record, as its file holds it now."""
        found = {}
        for nn in self.sids:
            path = os.path.join(self.work, nn, "record.json")
            if os.path.isfile(path):
                with open(path) as f:
                    found[nn] = json.load(f)
        return found

    def turn(self, nn: str, move: str) -> None:
        """Seat NN's conversation: its first message, then one turn ending on MOVE, just now."""
        # A bookmark is to the second, so each turn ends 5 seconds past the one before.
        self.said = getattr(self, "said", 0) + 5
        at = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() + self.said))
        path = os.path.join(self.root, f"{self.sids[nn]}.jsonl")
        with open(path, "w") as f:
            for d in ({"type": "user", "uuid": "u", "parentUuid": None, "timestamp": "2026-10-29T21:00:00.000Z",
                       "message": {"role": "user", "content": self.ASKED}},
                      {"type": "assistant", "uuid": "a", "parentUuid": "u", "timestamp": at, "message": {
                          "role": "assistant", "content": [{"type": "text", "text": f"Told.\n\n**Your move**\n{move}"}]}},
                      {"type": "system", "subtype": "turn_duration", "uuid": "s", "parentUuid": "a", "timestamp": at}):
                f.write(json.dumps(d) + "\n")
        TOOL.registry.TAILS.pop(path, None)

    def closed(self, printed: str) -> tuple:
        """What closing prints, and its exit, over a finish line whose command prints PRINTED."""
        with open(os.path.join(self.work, "11", "objectives.md"), "w") as f:
            f.write(f"# Fix · objectives\n\n- [x] Its test prints clean.\n  Run: `echo {printed}` → `clean`\n")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = TOOL.close("11")
        return out.getvalue(), code

    def stopped(self) -> str:
        """Seat 11's own Skill call of 9-stop: what its hook says."""
        args, out = STOP.hook.Words(()), io.StringIO()
        args.event = {"session_id": self.sids["11"]}
        end = lambda nn, sid: (shutil.rmtree(os.path.join(self.work, nn)), ([], ""))[1]
        with patch.object(STOP.hook, "words", lambda t: args), patch.object(STOP.sys, "argv", ["9-stop.py"]), \
                patch.object(STOP.hook, "answering", "PreToolUse"), patch.object(STOP, "copy_ended", lambda nn: ""), \
                patch.object(STOP, "behind", lambda w: ([], "")), patch.object(STOP, "written", lambda nn: set()), \
                patch.object(STOP, "shells", lambda pid: []), patch.object(STOP, "note"), \
                patch.object(STOP.successor, "saved", lambda nn: ("", False)), patch.object(STOP.registry, "end", end), \
                patch.object(STOP.panes, "me", lambda: ""), contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
            STOP.main()
        return out.getvalue()

    def woke(self) -> str:
        """What seat 10's one wait says, run to its limit at once."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            WAIT.seat_main("10", self.sids["10"], 0)
        return out.getvalue()

    def armed(self) -> bool:
        """Whether seat 10's turn, ending now, arms its one wait."""
        ran = []
        with patch.object(UNWATCHED, "waits", return_value=[]), \
                patch.object(UNWATCHED, "arm", side_effect=lambda sid: ran.append(sid) or sys.exit(0)), \
                patch.object(sys, "argv", ["unwatched.py", "arm"]), \
                patch("sys.stdin", io.StringIO(json.dumps({"session_id": self.sids["10"]}))), \
                contextlib.suppress(SystemExit):
            UNWATCHED.main()
        return bool(ran)

    # Guards: three builders refused their typed report, so I pasted each to its launcher by hand.
    def test_a_green_helper_files_its_report_stops_itself_and_wakes_its_launcher(self):
        self.assertTrue(self.armed())
        self.assertTrue(self.woke().startswith("Woke at its limit"))
        said, code = self.closed("clean")
        self.assertEqual(code, 0, said)
        self.assertIn("Call the Skill tool with `9-stop` now", said)
        with open(self.report) as f:
            told = f.read()
        for part in ("## Asked\n\nDone when: its test prints clean · 5 minutes.\n", "Holds, run again: clean\n",
                     "- .claude/tools/a.py\n"):
            self.assertIn(part, told)
        self.assertIn("Session 11 stopped its ports.", self.stopped())
        self.assertNotIn("11", self.entries())
        # It ended while its launcher's turn ran: that turn's end still arms the wait that tells it.
        self.assertTrue(self.armed())
        said = self.woke()
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn("State: stopped. Its report: `.claude/state/sessions/10/reports/11-fix/report.md`.", said)
        self.assertEqual(self.woke(), "Following and driving nothing.\n")

    def test_a_red_helper_stays_and_wakes_its_launcher_when_it_asks(self):
        said, code = self.closed("dirty")
        self.assertEqual(code, 1, said)
        self.assertIn("red · run again, it printed: dirty", said)
        self.assertIn('"Wait: session 10 answers <what blocks you>."', said)
        self.assertNotIn("9-stop", said)
        self.assertFalse(os.path.exists(self.report))
        self.assertIn("11", self.entries())
        for move in ("Ruling: keep the old name.", "Wait: session 10 answers which name stays."):
            self.turn("11", move)
            said = self.woke()
            self.assertTrue(said.startswith("Woke on 11."), said)

    # Guards: my advisor launched two builders --for me and ended on a Wait, with no wait armed. Both finished seven
    # minutes later, and nobody read them until I asked.
    def test_a_launched_session_s_finish_ask_and_break_wake_its_launcher_with_no_wait_armed_by_hand(self):
        with open(os.path.join(self.work, "10", "record.json")) as f:
            lead = {**json.load(f), "title": "10-advisor"}
        with open(os.path.join(self.work, "10", "record.json"), "w") as f:
            json.dump(lead, f)

        def launched(**row) -> None:
            self.turn("11", "Wait: my test runs.")
            WAIT.follow.release("10", ["11"])
            self.assertTrue(launch.arrive({"n": "11", "name": "fix", "message": self.ASKED, **row}, "p", "10"))
            self.assertTrue(self.armed())

        builder = {"for": "me", "work": "Code: edits spelled out"}
        for move in ("Action: stop this session. Type `/9-stop`.", "Wait: nothing of mine runs; the fix is landed."):
            with self.subTest(move):
                launched(**builder)
                self.turn("11", move)
                said = self.woke()
                self.assertTrue(said.startswith("Woke on 11."), said)
                self.assertIn("# 11-fix · you launched it.", said)
        # Bug: my advisor woke six times in 36 minutes, each to repeat a question its --for me launch asked me.
        for move, heard in (("Ruling: I land the fix now.", "Woke at its limit"),
                            ("Ruling: session 10 rules the name first.", "Woke on 11.")):
            with self.subTest(move):
                launched(**builder)
                self.turn("11", move)
                said = self.woke()
                self.assertTrue(said.startswith(heard), said)
        for kind in ("error", "capped", "full", "blocked"):
            with self.subTest(kind):
                launched(**builder)
                at = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() + 900))
                with patch.object(WAIT.finish, "read", return_value=WAIT.finish.found(kind, at)):
                    self.assertTrue(self.woke().startswith("Woke on 11."))
        # Its own run still going, or another session's work named, is no finish of its own.
        with self.subTest("still working"):
            launched(**builder)
            self.turn("11", "Wait: session 34 lands first, then I land.")
            self.assertTrue(self.woke().startswith("Woke at its limit"))
        # Its launcher drives it, then lets it go: it is heard still, and nothing read is told again.
        with self.subTest("driven, then let go"):
            launched(**builder)
            self.assertEqual(WAIT.successor.take("10", ["11"], "its start"), [])
            WAIT.successor.release("10", ["11"])
            self.assertTrue(WAIT.follow.hears("10", "11", self.entries()))
            self.turn("11", "Action: stop this session. Type `/9-stop`.")
            self.assertTrue(self.woke().startswith("Woke on 11."))
        # One I work with myself asks me, never its launcher.
        with self.subTest("with me"):
            launched(**{"for": "me", "work": "Thinking with me"})
            self.turn("11", "Ruling: agree items 1 to 4 on my page.")
            self.assertTrue(self.woke().startswith("Woke at its limit"))

    def test_a_line_naming_no_command_never_closes_a_helper(self):
        with open(os.path.join(self.work, "11", "objectives.md"), "w") as f:
            f.write("# Fix · objectives\n\n- [x] It works.\n")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(TOOL.close("11"), 1)
        self.assertIn("No Run line proves: It works.", out.getvalue())

    def test_a_helper_its_launcher_ends_wakes_nobody(self):
        with patch.object(STOP.registry, "end", lambda nn, sid: shutil.rmtree(os.path.join(self.work, nn))), \
                patch.object(STOP.successor, "saved", lambda nn: ("", False)), patch.object(STOP.ports, "end"), \
                patch.object(STOP.ports, "gone"), patch.object(STOP.iterm, "close"):
            self.assertIn("Session 11 successfully ended.", STOP.others(["11"], "10"))
        self.assertEqual(self.woke(), "Following and driving nothing.\n")


if __name__ == "__main__":
    unittest.main()
