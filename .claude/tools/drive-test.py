#!/usr/bin/env python3
"""Check a plan's drive refuses to end on a red line, pauses at its points and keeps a stopped session's work, on a
plan in a folder of its own, never a real seat."""

import importlib.util
import io
import json
import os
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import drive  # noqa: E402
import panes  # noqa: E402
import registry  # noqa: E402

spec = importlib.util.spec_from_file_location("drive_tool_test", os.path.join(HERE, "drive.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

STAMP = "%Y-%m-%dT%H:%M:%S"
LONG_AGO = "2026-01-01T00:00:00"


class FinishListTest(unittest.TestCase):
    """One mission, A1, its session stopped and its work kept; stage A closed before the take."""

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.seat = os.path.join(self.work.name, "90")
        os.makedirs(os.path.join(self.seat, "reports", "A1"))
        for p in (patch.object(registry, "WORK", self.work.name), patch.object(registry, "entries", return_value={}),
                  patch.object(registry, "claude_records", return_value={}),
                  patch.object(panes, "ids", return_value=set())):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.work.cleanup)
        open(os.path.join(self.seat, "reports", "A1", "transcript-91.md"), "w").close()
        with open(os.path.join(self.seat, "stages.json"), "w") as f:
            json.dump({"stages": [{"name": "A", "missions": [{"id": "A1", "name": "fix", "session": "91"}]}]}, f)
        with open(os.path.join(self.seat, "drive.json"), "w") as f:
            json.dump({"drive": "plan", "state": "running", "taken": time.strftime(STAMP),
                       "closed": {"A": LONG_AGO}}, f)

    def run_tool(self, verb, *keys, words=""):
        out = io.StringIO()
        with patch.object(sys, "argv", ["drive.py", verb, "90", *keys]), \
                patch.object(sys, "stdin", io.StringIO(words)), patch.object(sys, "stdout", out):
            tool.main()
        return out.getvalue()

    def holds(self):
        return tool.holds("90", drive.read("90"))

    # Guards: a drive of the plan ending with my finish lines still red; the layer export also names its lines.
    def test_a_red_line_holds_a_drive_of_the_plan(self):
        self.run_tool("finish", words="A member signs up on band 00.\nImplemented and verified.\n")
        self.assertEqual(self.holds(), ["Finish line 1 is red: A member signs up on band 00.",
                                        "Finish line 2 is red: Implemented and verified."])

    # Guards: the end of a drive no longer refusing while a finish line is red.
    def test_green_and_out_release_the_end_and_the_count_leaves_out_uncounted(self):
        self.run_tool("finish", words="One.\nTwo.\nThree.")
        self.run_tool("green", "1", words="Its screenshot.")
        said = self.run_tool("out", "2", words="Not needed, I said so.")
        self.assertIn("1 · green · One. · Its screenshot.", said)
        self.assertIn("2 · out · Two. · Not needed, I said so.", said)
        self.assertIn("Finish list: 1 of 2 green.", said)
        self.assertEqual(self.holds(), ["Finish line 3 is red: Three."])
        # The end itself refuses while a line is red, and names it.
        out = io.StringIO()
        with patch.object(sys, "argv", ["drive.py", "end", "90"]), patch.object(sys, "stdout", out), \
                self.assertRaises(SystemExit) as refused:
            tool.main()
        self.assertEqual((refused.exception.code, out.getvalue()), (1, "Finish line 3 is red: Three.\n"))
        self.assertEqual(drive.read("90")["state"], "running")
        self.run_tool("green", "3", words="Its test output.")
        self.assertEqual(self.holds(), [])
        self.run_tool("end")
        self.assertEqual(drive.read("90")["state"], "ended")


class PausePointTest(unittest.TestCase):
    """A plan on stand-ins: A1 and A2 in stage A, B1 in stage B needing
    both, a pause point after A1 and after stage A. Each mission stops,
    checked, when the test says, never through a session."""

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.seat = os.path.join(self.work.name, "90")
        os.makedirs(self.seat)
        self.gone = set()
        for p in (patch.object(registry, "WORK", self.work.name), patch.object(registry, "entries", return_value={}),
                  patch.object(registry, "claude_records", return_value={}),
                  patch.object(panes, "ids", return_value=set()),
                  patch.object(tool, "stages", self.stages),
                  patch.object(tool.needs_tool, "seen", lambda nn, p: (set(self.gone), set(self.gone)))):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.work.cleanup)
        self.put("stages.json", {"stages": [
            {"name": "A", "missions": [{"id": "A1", "name": "one", "session": "91"},
                                       {"id": "A2", "name": "two", "session": "92"}]},
            {"name": "B", "missions": [{"id": "B1", "name": "three",
                                        "needs": [{"on": "A1", "result": "one"}, {"on": "A2", "result": "two"}]}]}]})
        self.put("drive.json", {"drive": "plan", "state": "running", "taken": time.strftime(STAMP), "closed": {}})

    def stages(self, nn):
        with open(os.path.join(self.seat, "stages.json")) as f:
            got = json.load(f)["stages"]
        return [(chr(65 + i), [(m, m["id"] in self.gone) for m in s["missions"]]) for i, s in enumerate(got)]

    def put(self, name, got):
        with open(os.path.join(self.seat, name), "w") as f:
            json.dump(got, f)

    def kept(self, mid, number):
        os.makedirs(os.path.join(self.seat, "reports", mid), exist_ok=True)
        open(os.path.join(self.seat, "reports", mid, f"transcript-{number}.md"), "w").close()

    def run_tool(self, verb, *keys, words=""):
        """What the verb printed. Its exit code lands in self.code: 0 when it
        returned, PAUSED once it reached a pause point."""
        out, self.code = io.StringIO(), 0
        with patch.object(sys, "argv", ["drive.py", verb, "90", *keys]), \
                patch.object(sys, "stdin", io.StringIO(words)), patch.object(sys, "stdout", out):
            try:
                tool.main()
            except SystemExit as e:
                if not isinstance(e.code, int):
                    raise
                self.code = e.code
        return out.getvalue()

    # Guards: a drive running past a pause point I set, launching work while I am away.
    def test_a_drive_pauses_at_each_point_and_resumes_exactly_there(self):
        self.assertIn("Pause points: after stage A, after A1.", self.run_tool("point", "A", "A1"))
        said = self.run_tool("show")
        self.assertNotIn("Pause point reached", said)
        self.assertEqual(self.code, 0)
        # A1's work is kept: the drive pauses there, and launches nothing.
        self.kept("A1", "91")
        said = self.run_tool("show")
        self.assertEqual(self.code, drive.PAUSED)
        self.assertIn("Pause point reached: after A1. Nothing new launches.", said)
        self.assertIn("Finished: A1. Look at", said)
        self.assertIn('Next: nothing launches or stops until "Resume the drive."', said)
        self.assertEqual(drive.read("90")["state"], "paused")
        self.assertNotIn("launch B1", self.run_tool("show"))
        self.assertEqual(self.code, 0)
        # Resumed, it goes on from there: A1 stopped, A2 still runs, and A1 never pauses it again.
        self.gone.add("A1")
        said = self.run_tool("resume")
        self.assertNotIn("Pause point reached", said)
        self.assertEqual(self.code, 0)
        # A2 runs on seat 92: every line names it A2, never 92.
        self.assertIn("It runs A2.", said)
        self.assertIn("then wait on A2.", said)
        self.assertNotIn("92", said)
        # Stage A stops and closes: the drive pauses there, and B1, though
        # both its needs stopped, waits on the pause.
        self.gone |= {"A1", "A2"}
        self.kept("A2", "92")
        said = self.run_tool("close", "A", words="A1 and A2 wrote their files.")
        self.assertEqual(self.code, drive.PAUSED)
        self.assertIn("Pause point reached: after stage A. Nothing new launches.", said)
        self.assertIn("Finished: A1, A2.", said)
        self.assertNotIn("launch B1", said)
        said = self.run_tool("resume")
        self.assertIn("then launch B1 while a seat is free: write its mission, queue it, fire the launch page.",
                      said)
        self.assertEqual(drive.read("90")["passed"], ["A1", "A"])


class BatchTest(PausePointTest):
    """Team lead 90's stages, driven by 03, whose thinker is 06."""

    def setUp(self):
        super().setUp()
        for nn, got in (("90", {"by": "03"}), ("03", {"thinker": "06"})):
            os.makedirs(os.path.join(self.work.name, nn, "autonomous-drive"))
            with open(os.path.join(self.work.name, nn, "autonomous-drive", "drive.json"), "w") as f:
                json.dump(got, f)

    test_a_drive_pauses_at_each_point_and_resumes_exactly_there = None

    def text(self, name):
        with open(os.path.join(self.seat, "points", name)) as f:
            return f.read()

    # Guards: 3 December, wave 8 item 25: fifteen finished missions each nudged the thinker alone in 72 minutes.
    def test_finished_missions_points_go_up_as_one_batch_at_the_close(self):
        said = self.run_tool("batch", "A1", words="A stale line in the-rows.md.")
        self.assertIn("points/waiting.md", said)
        self.assertNotIn("type into", said)
        self.run_tool("batch", "A2", words="One stand-in, the trial's length.")
        # Each stage's close is the one moment they go up, all together.
        self.gone |= {"A1", "A2"}
        said = self.run_tool("close", "A", words="Both wrote their files.")
        self.assertIn("type into session 06's pane, with `message`, that stage A's points wait in "
                      , said)
        self.assertIn("/90/points/A.md", said.replace(os.sep, "/"))
        self.assertEqual(self.text("A.md"), "## A1\n\nA stale line in the-rows.md.\n\n"
                                            "## A2\n\nOne stand-in, the trial's length.\n\n")
        self.assertFalse(os.path.exists(os.path.join(self.seat, "points", "waiting.md")))

    def test_a_close_with_no_point_tells_the_thinker_nothing(self):
        self.gone |= {"A1", "A2"}
        said = self.run_tool("close", "A", words="Both wrote their files.")
        self.assertNotIn("session 06", said)

    def test_a_point_from_a_closed_stage_goes_up_at_the_next_close(self):
        self.gone |= {"A1", "A2"}
        self.run_tool("close", "A", words="Both.")
        self.run_tool("batch", "A1", words="Found later.")
        self.gone.add("B1")
        self.assertIn("stage B's points", self.run_tool("close", "B", words="Third."))
        self.assertIn("## A1\n\nFound later.", self.text("B.md"))

    def test_a_lead_with_no_thinker_keeps_its_points_and_types_nothing(self):
        os.remove(os.path.join(self.seat, "autonomous-drive", "drive.json"))
        self.run_tool("batch", "A1", words="A stale line.")
        self.gone |= {"A1", "A2"}
        said = self.run_tool("close", "A", words="Both.")
        self.assertNotIn("points wait", said)
        self.assertIn("Points kept in", said)

    def test_batch_refuses_a_mission_outside_the_plan_and_no_words(self):
        for keys, words in ((("Z9",), "x"), (("A1",), " ")):
            with self.assertRaises(SystemExit):
                self.run_raw("batch", *keys, words=words)

    def run_raw(self, verb, *keys, words=""):
        with patch.object(sys, "argv", ["drive.py", verb, "90", *keys]), \
                patch.object(sys, "stdin", io.StringIO(words)), patch.object(sys, "stdout", io.StringIO()):
            tool.main()


class KeepTest(unittest.TestCase):
    """Session 91's made-up folder, kept for team lead 90's mission A1."""

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        for p in (patch.object(registry, "WORK", self.work.name),
                  patch.object(drive.transcripts, "copy", return_value=False)):
            p.start()
            self.addCleanup(p.stop)
        self.put("report.md", "Done.")

    def put(self, rel, text="x"):
        path = os.path.join(registry.folder("91"), rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def kept(self):
        drive.keep("90", "A1", "91")
        dst = drive.report("90", "A1")
        return sorted(os.path.relpath(os.path.join(b, n), dst) for b, _, ns in os.walk(dst) for n in ns)

    # Guards: a stopped mission's work, its report, notes or looks pictures, lost because the keep left it behind.
    def test_keep_leaves_every_other_screenshot_behind(self):
        # With no looks/ yet, every other file is kept and no screenshot.
        self.put("playwright/page-1.png")
        self.put("notes/plan.md")
        self.assertEqual(self.kept(), ["notes/plan.md", "report.md"])
        self.put("looks/sign-up/form/review-open-1500.png")
        self.put("walk/app/demo/sign-up/1.png")
        self.put("shot.jpg")
        self.put("lookser/a.png")
        self.assertEqual(self.kept(), ["looks/sign-up/form/review-open-1500.png", "notes/plan.md", "report.md"])


if __name__ == "__main__":
    unittest.main()
