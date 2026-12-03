#!/usr/bin/env python3
"""Check that my advisor's launch is refused without --for me, and which
rows a launch takes.

Session 01, 01-advisor, launches a session with no --for me: refused. A
plan whose missions changed stage and kept their ids launches by its
needs, its pause points and its order, never by a letter."""

import importlib.util
import json
import os
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("launch_tool_test", os.path.join(HERE, "launch.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
import launch  # noqa: E402  lib/launch.py, which the tool put in reach
import needs  # noqa: E402
import registry  # noqa: E402


class AdvisorLaunch(unittest.TestCase):
    # Guards: the refusal of a launch by my advisor's seat without --for me
    def test_advisor_session_without_for_me_is_refused(self):
        self.assertTrue(tool.refusal("01-advisor", "session", False))


class PlannedSeat(unittest.TestCase):
    """Seat 40, unclaimed, holds its team's plan, put there by the row of
    teams session 01 holds. Seat 41 holds a stopped session's work."""

    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        for target, name, value in ((registry, "WORK", self.root.name), (registry, "ROOT", self.root.name),
                                    (launch, "live", lambda: set()), (launch, "line", lambda row: "claude")):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)
        for n, name, text in (("40", "stages.json", json.dumps({"stages": []})), ("40", "missions/A1-one.md", "# A1"),
                              ("40", "planned", "01\n"), ("41", "report.md", "Mine.")):
            path = os.path.join(registry.folder(n), name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(text)

    def wrong(self, n: str, message: str) -> list:
        return launch.problems([{"n": n, "name": "night two", "message": message}])

    # Guards: on 3 December team 40's press launched nothing: its own plan read as a stopped session's work.
    def test_a_team_launches_on_the_seat_its_plan_waits_in(self):
        self.assertEqual(self.wrong("40", "/autonomous-drive take 01"), [])

    # Guards: any other launch on that seat would claim the plan's folder.
    def test_any_other_launch_on_that_seat_is_refused(self):
        for message in ("Go.", "/autonomous-drive take 02", "/autonomous-drive take 010", ""):
            self.assertEqual(self.wrong("40", message),
                             ["Row 1: 40's folder holds its team's plan, for session 01's row of teams alone."], message)

    def test_a_stopped_sessions_work_is_still_refused(self):
        self.assertEqual(self.wrong("41", "/autonomous-drive take 01"),
                         ["Row 1: 41's folder holds a stopped session's work."])


class Going(unittest.TestCase):
    """A1 stopped, checked. A5 sits in stage B and B2 in stage C, their ids
    kept: A5 and B1 need A1, B2 needs B1. The page's rows stand in their
    ids' order, with one row of no mission."""

    PLAN = {"stages": [
        {"name": "Stage A", "pause": "look", "missions": [{"id": "A1", "name": "one", "session": "71"},
                                                          {"id": "A2", "name": "two"}]},
        {"name": "Stage B", "missions": [{"id": "B1", "name": "three", "needs": [{"on": "A1", "result": "its work"}]},
                                         {"id": "A5", "name": "four", "needs": [{"on": "A1", "result": "its work"}]}]},
        {"name": "Stage C", "missions": [{"id": "B2", "name": "five", "needs": [{"on": "B1", "result": "its work"}]}]}]}
    ROWS = [{"uid": 1, "mission": "A2"}, {"uid": 2, "mission": "A5"}, {"uid": 3, "name": "mine"},
            {"uid": 4, "mission": "B1"}, {"uid": 5, "mission": "B2"}]

    def taken(self, passed: list, seats: int) -> list:
        ready = needs.ready(self.PLAN, {"A1"}, {"A1"}, passed)
        return [r.get("mission", "none") for r in launch.going(self.ROWS, ready, seats)]

    # Guards: a launch choosing or ordering its rows by a mission's letter
    def test_a_launch_takes_the_same_rows_where_a_letter_differs_from_its_stage(self):
        """A launch takes the same rows, in the same order, whatever a row's stage reads."""
        self.assertEqual(needs.faults(self.PLAN, "70", {"A1"}), [])
        # Stage A's pause holds A5, of stage B, its letter A or not.
        self.assertEqual(self.taken([], 9), ["A2", "none"])
        # Passed, each ready row goes, in the page's order.
        self.assertEqual(self.taken(["A"], 9), ["A2", "A5", "none", "B1"])
        # Two seats go to the plan's first two, so B1 goes before A5.
        self.assertEqual(self.taken(["A"], 2), ["A2", "none", "B1"])
        self.assertEqual(self.taken(["A"], 0), ["none"])


if __name__ == "__main__":
    unittest.main()
