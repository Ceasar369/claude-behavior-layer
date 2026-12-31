#!/usr/bin/env python3
"""Check a handed-over seat's successor message, and how many hand-overs a seat takes, never a real seat."""

import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(CLAUDE, "lib"))

import handover  # noqa: E402
import registry  # noqa: E402

spec = importlib.util.spec_from_file_location("session_resume_test", os.path.join(CLAUDE, "hooks", "session-resume.py"))
resume = importlib.util.module_from_spec(spec)
spec.loader.exec_module(resume)


class Successor(unittest.TestCase):
    def message(self, plan: bool) -> str:
        with tempfile.TemporaryDirectory() as seat:
            if plan:
                with open(os.path.join(seat, "stages.json"), "w") as f:
                    f.write("{}\n")
            with patch.object(handover.registry, "folder", return_value=seat), \
                    patch.object(handover, "progress", return_value={}), \
                    patch.object(handover.successor, "line", return_value=""), \
                    patch.object(handover.successor, "watching", return_value=[]):
                return handover.message("05")

    # Guards: a lead's successor sent to a skill that no longer exists, or any other seat's sent elsewhere.
    def test_every_seat_runs_session_successor(self):
        said = self.message(plan=True)
        self.assertTrue(said.endswith("Then run `/session-resume`."), said)
        self.assertNotIn("team-successor", said)
        self.assertTrue(self.message(plan=False).endswith("Then run `/session-resume`."))

    # Guards: a successor reading again each past conversation its predecessor had read whole.
    def test_a_successor_reads_the_report_and_only_the_conversations_it_lacks(self):
        # Files in the order they were written, then the ones the successor reads.
        for wrote, reads in ((("1.md", "2.md", "report.md", "3.md"), ["report.md", "3.md"]),
                             (("report.md", "1.md"), ["report.md", "1.md"]),
                             # Resumed with no report of its own: what came after the report is read too.
                             (("report.md", "1.md", "2.md", "3.md"), ["report.md", "2.md", "3.md"]),
                             (("1.md", "2.md"), ["1.md", "2.md"])):
            with self.subTest(wrote), tempfile.TemporaryDirectory() as seat, \
                    patch.object(handover.registry, "folder", return_value=seat), \
                    patch.object(handover, "progress", return_value={}), \
                    patch.object(handover.successor, "line", return_value=""):
                os.makedirs(os.path.join(seat, "handovers"))
                for at, name in enumerate(wrote):
                    path = os.path.join(seat, "handovers", name)
                    open(path, "w").close()
                    os.utime(path, (1000 + at, 1000 + at))
                said = handover.message("05")
                self.assertEqual([n for n in ("report.md", "1.md", "2.md", "3.md") if f"handovers/{n}`" in said], reads)


class Report(unittest.TestCase):
    """Seat 05 is handed over by a press: its report first, then its successor."""

    def press(self, writes: bool, finished: str = "idle", copies: int = 0, stuck: bool = False,
              mission: bool = True) -> tuple:
        """Each line the press types into seat 05, and what it says if it fails."""
        with tempfile.TemporaryDirectory() as seat:
            os.makedirs(os.path.join(seat, "handovers"))
            for k in range(copies):
                open(os.path.join(seat, "handovers", f"{k + 1}.md"), "w").close()
            typed, steps = [], []

            def say(pane, line, **_):
                typed.append(line)
                if writes and line.startswith("/session-report"):
                    open(os.path.join(seat, "handovers", "report.md"), "w").close()
                return not line.startswith("/session-resume")
            with patch.object(handover.registry, "folder", return_value=seat), \
                    patch.object(handover, "carried", return_value={"account": "1"}), \
                    patch.object(handover, "ACCOUNTS", ["1"]), \
                    patch.object(handover, "capped", return_value=mission), \
                    patch.object(handover, "status", return_value="idle"), \
                    patch.object(handover.finish, "read", return_value=handover.finish.found(finished)), \
                    patch.object(handover.hear, "until", side_effect=lambda check, *a, **k: check()), \
                    patch.object(handover, "note", side_effect=lambda nn, **step: steps.append(step)), \
                    patch.object(handover.panes, "say", side_effect=say):
                handover.press("05", {"session_id": "s05"}, "pane-1", {"account": "", "model": "", "effort": ""}, 0,
                               stuck=stuck)
            return [line.split(" account")[0] for line in typed], steps

    # Guards: a seat handed over with no report, so its successor read every conversation again.
    def test_a_press_has_the_report_written_before_the_successor_is_launched(self):
        both = ["/session-report handover", "/session-resume 05"]
        self.assertEqual(self.press(writes=True)[0], both)
        # It wrote none: its conversations are read instead.
        self.assertEqual(self.press(writes=False)[0], both)
        # It cannot write one, its stuck.md is its report, or its limit refuses it: never asked.
        for why in ({"finished": "full"}, {"finished": "capped"}, {"stuck": True}, {"copies": 3}):
            self.assertEqual(self.press(writes=True, **why)[0], both[1:], why)
        # A seat with no cap is asked at any count.
        self.assertEqual(self.press(writes=True, copies=3, mission=False)[0], both)


class Stuck(unittest.TestCase):
    """Seat 12 is stuck on mission HJ, its lead at seat 10."""

    # Guards: a fresh session reading its predecessor's whole conversation first, and so its stuck view.
    def test_a_stuck_seats_successor_reads_its_mission_and_not_its_conversation(self):
        with tempfile.TemporaryDirectory() as seat, \
                patch.object(handover.registry, "folder", return_value=seat), \
                patch.object(handover.registry, "entries", return_value={"12": {"claimed": "2026-12-15T12:55:44"}}), \
                patch.object(handover.missions, "file", return_value=".claude/state/sessions/10/missions/HJ-look.md"), \
                patch.object(handover.successor, "line", return_value=""), \
                patch.object(handover.successor, "watching", return_value=[]), \
                patch.object(handover.page, "typable", return_value=("", {}, "pane-1")), \
                patch.object(handover.context, "crossed", return_value=0), \
                patch.object(handover, "press") as press:
            # No page saying what failed: nothing is handed over.
            self.assertIn("stuck.md", handover.hand("12", "10", stuck=True))
            press.assert_not_called()
            with open(os.path.join(seat, "stuck.md"), "w") as f:
                f.write("The Release paths fail in setup.\n")
            handover.hand("12", "10", stuck=True)
            self.assertTrue(press.call_args.kwargs["stuck"])
            with patch.object(handover, "progress", return_value={"step": "launching", "by": "10", "stuck": True}):
                said = handover.message("12")
        for part in ("`12 keep`", "missions/HJ-look.md", "12/stuck.md", "missions/HJ-walk/", "Session 10 drives you"):
            self.assertIn(part, said)
        self.assertNotIn("read every file in", said)


class Listed(unittest.TestCase):
    """Seat 12 is handed over by seat 10, which drives it."""

    # Guards: a successor waiting for a typed word, its checklist open at the next line.
    def test_a_checklists_successor_goes_on_and_any_other_waits_for_its_driver(self):
        with patch.object(handover, "progress", return_value={"step": "launching", "by": "10"}), \
                patch.object(handover, "reads", return_value=["1.md"]), \
                patch.object(handover.successor, "line", return_value=""):
            with patch.object(handover, "by_checklist", return_value=True):
                said = handover.message("12")
            self.assertIn("run `/session-resume`, and go on by your checklist at once", said)
            self.assertNotIn("stay idle", said)
            with patch.object(handover, "by_checklist", return_value=False):
                self.assertIn("Then stay idle.", handover.message("12"))


class Account(unittest.TestCase):
    """Seat 05 is handed over. System sets opus at medium on account 4, and its order's next is 3."""

    # Walks a ruled branch: a successor naming no account, its seat keeping none,
    # takes my account rule's, and the pill named next still takes the order's.
    def test_a_successor_naming_no_account_takes_my_account_rules(self):
        def typed(kept: dict, **pick) -> str:
            """The line one press types, its seat keeping `kept`, its picks `pick`."""
            said = []
            with patch.object(handover, "carried", return_value=kept), \
                    patch.object(handover, "ACCOUNTS", ["1", "3", "4"]), \
                    patch.object(handover.accounts, "model", return_value="opus"), \
                    patch.object(handover.accounts, "effort", return_value="medium"), \
                    patch.object(handover.accounts, "ruled",
                                 side_effect=lambda m, e: "4" if (m, e) == ("opus", "medium") else ""), \
                    patch.object(handover.accounts, "take", return_value="3"), \
                    patch.object(handover, "note", side_effect=lambda nn, **step: said.append(step.get("typed"))), \
                    patch.object(handover.panes, "say", return_value=False):
                handover.press("05", {}, "pane-1", {"account": "", "model": "", "effort": "", **pick}, 0, stuck=True)
            return said[0]

        self.assertTrue(typed({}).endswith(" 05 account 4"))
        self.assertIn(" account 3", typed({}, account=handover.NEXT))
        self.assertIn(" account 3", typed({}, effort="high"))
        self.assertIn(" account 4", typed({"model": "fable"}, model=handover.SYSTEM))
        self.assertTrue(typed({"account": "1"}).endswith(" account 1"))
        self.assertIn(" account 3", typed({"account": "1"}, account="3"))


class Limit(unittest.TestCase):
    """The hook behind /session-resume, on a made-up sessions folder."""

    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.work, self.launched, self.message = root.name, [], handover.message
        for p in (patch.object(registry, "WORK", root.name),
                  patch.object(registry, "folder", side_effect=lambda nn: os.path.join(root.name, nn)),
                  patch.object(handover, "carried", return_value={}),
                  patch.object(handover, "message", return_value="Take the seat."),
                  patch.object(registry, "claude_records", return_value={}),
                  patch.object(resume.transcripts, "find", side_effect=lambda nn: ("", f"{nn}-a-lead")),
                  patch.object(resume.subprocess, "run", side_effect=self.launch)):
            p.start()
            self.addCleanup(p.stop)

    def launch(self, cmd, **_):
        self.launched.append(cmd)
        return resume.subprocess.CompletedProcess(cmd, 0, "", "")

    def seat(self, nn: str, copies: int, missions: list = ()) -> None:
        """Seat NN with its saved conversations, and its plan's missions."""
        at = os.path.join(self.work, nn)
        os.makedirs(os.path.join(at, "handovers"))
        for k in range(copies):
            open(os.path.join(at, "handovers", f"{k + 1}.md"), "w").close()
        files = {"record.json": json.dumps({"title": f"{nn}-a-lead"})}
        if missions:
            files["stages.json"] = json.dumps({"stages": [{"name": "Stage A", "missions": list(missions)}]})
        for name, text in files.items():
            with open(os.path.join(at, name), "w") as f:
                f.write(text)

    def resume(self, nn: str) -> str:
        out = io.StringIO()
        event = io.StringIO(json.dumps({"prompt": f"/session-resume {nn}"}))
        with patch.object(sys, "stdin", event), contextlib.redirect_stdout(out), contextlib.suppress(SystemExit):
            resume.main()
        return out.getvalue()

    # Guards: a seat I talk with, a team lead or an advisor closed at its fourth hand-over;
    # a small mission handed over past three, instead of closing for its lead to split.
    def test_only_a_running_plans_mission_is_refused_its_fourth_hand_over(self):
        # Seat 60 leads a plan: its mission A1 became seat 61, A2 seat 62.
        self.seat("60", 4, [{"id": "A1", "session": "61", "title": "61-a-lead"},
                            {"id": "A2", "session": "62", "title": "62-a-lead"}])
        self.seat("61", 4)
        self.seat("62", 3)
        self.seat("70", 4)
        self.seat("71", 9)
        for n in ("60", "62", "70", "71"):
            with self.subTest(n):
                self.assertIn("successfully launched", self.resume(n))
        self.assertEqual(len(self.launched), 4)
        said = self.resume("61")
        self.assertIn("Seat 61, mission A1 of session 60's plan, already handed over 3 times, its limit.", said)
        self.assertIn("It closes, and session 60 splits the work left.", said)
        self.assertEqual(len(self.launched), 4)

    # Guards: one area's session closed at its fourth handover, its work cut for other sessions.
    def test_a_mission_keeping_a_checklist_is_handed_over_as_often_as_it_needs(self):
        self.seat("60", 0, [{"id": "AA", "session": "61", "title": "61-a-lead", "checklist": True},
                            {"id": "AB", "session": "62", "title": "62-a-lead"}])
        self.seat("61", 7)
        self.assertIn("successfully launched", self.resume("61"))
        # No mark in its plan: the skill its session ran says it.
        self.seat("62", 4)
        for skill in ("coder-checklist", "session-checklist"):
            with self.subTest(skill):
                with open(os.path.join(self.work, "62", "handovers", "2.md"), "w") as f:
                    f.write("## Session\n\n→ ran session-report handover\n")
                self.assertIn("its limit", self.resume("62"))
                with open(os.path.join(self.work, "62", "handovers", "2.md"), "w") as f:
                    f.write(f"## Session\n\n→ ran {skill} the search area\n")
                self.assertIn("successfully launched", self.resume("62"))
                # Its successor goes on by its list, and waits for no word of its driver's.
                with patch.object(handover, "progress", return_value={"step": "launching", "by": "60"}), \
                        patch.object(handover.successor, "line", return_value=""):
                    self.assertIn("go on by your checklist at once", self.message("62"))

    # Guards: my advisor's resume refused by the launch tool, which sent it back to the resume.
    def test_my_advisors_resume_passes_the_launch_tools_check(self):
        spec = importlib.util.spec_from_file_location("launch_tool_test", os.path.join(CLAUDE, "tools", "launch.py"))
        launch = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(launch)
        self.seat("20", 1)
        self.resume("20")
        cmd = self.launched[-1]
        purpose = cmd[cmd.index("--for") + 1] if "--for" in cmd else ""
        self.assertEqual(launch.refusal("90-team10-advisor", "session", purpose), "")


if __name__ == "__main__":
    unittest.main()
