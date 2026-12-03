#!/usr/bin/env python3
"""Check that a paused drive's launch page launches no mission, and that
each mission counts under its stage, on lib/trial.py's made-up folder.

  launch-page-test.py
"""

import importlib.util
import json
import os
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("launch_page_test", os.path.join(HERE, "launch-page.py"))
lp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lp)
import launch  # noqa: E402
import trial  # noqa: E402


def text(d: dict) -> str:
    return json.dumps(d, indent=2) + "\n"


class Drawn(unittest.TestCase):
    """The launch page's pause and stages, from the made-up folder."""

    def setUp(self):
        world = trial.world()
        self.w = world.__enter__()
        self.addCleanup(world.__exit__, None, None, None)

    # Guards: a mission launching while I hold the drive paused
    def test_a_paused_drive_launches_no_ready_mission_until_resumed(self):
        """Session 05's A1 is queued, needing nothing, and its drive runs.
        Paused, nothing launches, A2 added mid-drive included. Resumed, both go."""
        stages = [{"name": "Stage A", "missions": [{"id": "A1", "name": "first", "queued": "2026-11-24T08:40:00"}]}]
        self.w.put("05", "stages.json", json.dumps({"stages": stages}))
        rows = [{"uid": 1, "mission": "A1", "name": "first", "message": "Go."}]
        self.w.put("05", "launch.json", text({"after": "needs", "rows": rows}))
        lp.drive.write("05", {"drive": "plan", "state": "running", "taken": "", "closed": {}, "passed": []})
        with patch.object(launch, "free", lambda **_: ["seat"]):
            self.assertEqual(lp.ready("05", rows), (["A1"], 1))
            lp.drive.pause("05")
            stages[0]["missions"].append({"id": "A2", "name": "late", "queued": "2026-11-24T08:45:00"})
            self.w.put("05", "stages.json", json.dumps({"stages": stages}))
            rows.append({"uid": 2, "mission": "A2", "name": "late", "message": "Go."})
            self.assertEqual(lp.ready("05", rows), ([], 0))
            self.assertEqual(lp.waiting("05", rows), "Launches once you resume the drive")
            lp.drive.resume("05")
            self.assertEqual(lp.ready("05", rows), (["A1", "A2"], 1))

    # Guards: the page naming a stage by a mission's letter, once the mission changed stage and kept its id
    def test_a_mission_counts_under_the_stage_it_sits_in(self):
        """A5 sits in stage C and B2 in stage D, their ids kept. A2's card
        reads stage B. The lines come in the stages' order."""
        need = lambda on: [{"on": on, "result": f"{on}'s work"}]
        stages = [[{"id": "A1"}], [{"id": "B1", "needs": need("A1")}, {"id": "A2"}],
                  [{"id": "A5", "needs": need("B1")}, {"id": "C1", "needs": need("B1")}],
                  [{"id": "B2", "needs": need("A5")}]]
        for s in stages:
            for m in s:
                m["name"] = f"mission {m['id']}"
        self.w.put("05", "stages.json", json.dumps({"stages": [
            {"name": f"Stage {chr(65 + i)}", "missions": ms} for i, ms in enumerate(stages)]}))
        rows = [{"uid": i, "mission": k, "name": f"mission {k}", "message": "Go."}
                for i, k in enumerate(("A1", "A2", "B2", "A5", "B1", "C1"), 1)]
        self.w.put("05", "launch.json", text({"rows": rows}))
        shown, folds = lp.folded("05", rows)
        self.assertEqual([r["mission"] for r in shown], ["A1", "A2"])
        self.assertEqual(folds, ["Stage B: 1 mission, waits on stage A",
                                 "Stage C: 2 missions, waits on stage B",
                                 "Stage D: 1 mission, waits on stage C"])
        self.assertIn("mission A2, stage B<", lp.drawn("05"))
        # A mission no plan holds keeps its letter.
        self.assertEqual(launch.stage({"mission": "E4"}, lp.plans.plan("05")), "E")
        self.assertEqual(launch.stage({"mission": "E4"}), "E")


if __name__ == "__main__":
    unittest.main()
