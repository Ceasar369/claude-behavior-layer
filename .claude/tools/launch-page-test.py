#!/usr/bin/env python3
"""Checks that a paused drive's launch page launches no mission, on lib/trial.py's made-up folder."""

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
    """The launch page's pause, from the made-up folder."""

    def setUp(self):
        world = trial.world()
        self.w = world.__enter__()
        self.addCleanup(world.__exit__, None, None, None)

    # Guards: a mission launching while I hold the drive paused
    def test_a_paused_drive_launches_no_ready_mission_until_resumed(self):
        """A1 is queued, needing nothing, and its drive runs. Paused, nothing launches, A2 added mid-drive included. Resumed, both go."""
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

    # Guards: Launch pressed on a session's rows while its drive sat paused.
    # The page answered "No row it names is on this page.", hiding the pause.
    def test_a_press_on_a_paused_drive_names_the_pause_and_what_lifts_it(self):
        stages = [{"name": "Stage A", "missions": [{"id": "A1", "name": "first", "queued": "2026-11-24T08:40:00"}]}]
        self.w.put("05", "stages.json", json.dumps({"stages": stages}))
        rows = [{"uid": 1, "mission": "A1", "name": "first", "message": "Go."}]
        self.w.put("05", "launch.json", text({"rows": rows}))
        lp.drive.write("05", {"drive": "plan", "state": "paused", "taken": "", "closed": {}, "passed": []})
        form = {"rows": [json.dumps(rows)], "seen": ["[1]"], "only": ["[1]"], "act": ["launch"]}
        with patch.object(launch, "free", lambda *_, **__: ["51"]):
            got = lp.take_for("05", [""], run=lambda *_: None)(form)
        self.assertEqual(got, "Nothing launched. Session 05's drive is paused, so no mission launches. "
                              "Send \"Resume the drive.\" to session 05. Its drive then launches each ready mission.")
        print(f"refused: {got}")


if __name__ == "__main__":
    unittest.main()
