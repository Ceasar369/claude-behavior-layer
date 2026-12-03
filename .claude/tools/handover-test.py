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

spec = importlib.util.spec_from_file_location("handover_resume_test", os.path.join(CLAUDE, "hooks", "handover-resume.py"))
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

    # Guards: a lead's successor sent to a skill that no longer exists.
    def test_a_lead_seat_runs_session_successor(self):
        said = self.message(plan=True)
        self.assertTrue(said.endswith("Then run `/session-successor`."), said)
        self.assertNotIn("team-successor", said)

    # Guards: any other seat's successor sent elsewhere.
    def test_any_other_seat_runs_session_successor(self):
        self.assertTrue(self.message(plan=False).endswith("Then run `/session-successor`."))


class Limit(unittest.TestCase):
    """The hook behind /handover-resume, on a made-up sessions folder."""

    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.work, self.launched = root.name, []
        for p in (patch.object(registry, "WORK", root.name),
                  patch.object(registry, "folder", side_effect=lambda nn: os.path.join(root.name, nn)),
                  patch.object(handover, "carried", return_value={}),
                  patch.object(handover, "message", return_value="Take the seat."),
                  patch.object(resume.subprocess, "run", side_effect=self.launch)):
            p.start()
            self.addCleanup(p.stop)

    def launch(self, cmd, **_):
        self.launched.append(cmd)
        return resume.subprocess.CompletedProcess(cmd, 0, "", "")

    def seat(self, nn: str, copies: int, lifted: str = "", missions: list = ()) -> None:
        """Seat NN with its saved conversations, my words lifting its cap, and its plan's missions."""
        at = os.path.join(self.work, nn)
        os.makedirs(os.path.join(at, "handovers"))
        for k in range(copies):
            open(os.path.join(at, "handovers", f"{k + 1}.md"), "w").close()
        files = {"record.json": json.dumps({"title": f"{nn}-a-lead"})}
        if lifted:
            files["night.md"] = f"# Rules\n\nSeat {lifted}'s cap is lifted. I ruled it on 2 December 2026.\n"
        if missions:
            files["stages.json"] = json.dumps({"stages": [{"name": "Stage A", "missions": list(missions)}]})
        for name, text in files.items():
            with open(os.path.join(at, name), "w") as f:
                f.write(text)

    def resume(self, nn: str) -> str:
        out = io.StringIO()
        event = io.StringIO(json.dumps({"prompt": f"/handover-resume {nn}"}))
        with patch.object(sys, "stdin", event), contextlib.redirect_stdout(out), contextlib.suppress(SystemExit):
            resume.main()
        return out.getvalue()

    UNLAUNCHED = [{"id": "A1", "session": "31", "queued": "2026-12-02T11:01:45"}, {"id": "A2"}]

    # Guards: 2 December: a seat whose cap I lifted, its plan not finished, refused a hand-over past its limit.
    def test_a_fourth_hand_over_goes_on_while_a_lifted_seats_plan_holds_a_mission_not_launched(self):
        self.seat("30", 4, "30", self.UNLAUNCHED)
        said = self.resume("30")
        self.assertIn("successfully launched", said)
        self.assertEqual(len(self.launched), 1)
        self.seat("33", 5, "33", [{"id": "A1", "again": {"n": "31", "account": "1"}}])
        self.assertIn("successfully launched", self.resume("33"))

    # Guards: the lift reaching a seat it was not ruled for, or lasting past its plan
    def test_a_fourth_hand_over_stays_refused_for_every_other_seat(self):
        done = [{"id": "A1", "session": "31"}, {"id": "A2", "queued": "2026-12-02T11:01:45"}]
        cases = {"no ruling, a plan to launch": ("", self.UNLAUNCHED),
                 "another seat's ruling": ("30", self.UNLAUNCHED),
                 "no plan": ("own", []), "every mission launched": ("own", done)}
        for n, (why, (lifted, missions)) in enumerate(cases.items(), 40):
            with self.subTest(why):
                self.seat(str(n), 4, str(n) if lifted == "own" else lifted, missions)
                said = self.resume(str(n))
                self.assertIn(f"Seat {n} already handed over 3 times, its limit. It closes instead", said)
        self.assertEqual(self.launched, [])

    # Guards: a seat's first three hand-overs, refused by the limit or by the lift's check
    def test_three_hand_overs_go_on_anywhere(self):
        for n, copies in (("40", 1), ("41", 2), ("42", 3)):
            self.seat(n, copies)
            self.assertIn("successfully launched", self.resume(n))
        self.assertEqual(len(self.launched), 3)


if __name__ == "__main__":
    unittest.main()
