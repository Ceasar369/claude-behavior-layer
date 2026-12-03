#!/usr/bin/env python3
"""Check registry.remove: a team lead's stop hands its looks pictures to its driver.

Each test builds a made-up sessions folder in a temporary place, standing
in for registry.WORK, and names no running session. Its drive: driver 30,
thinker 05, team 50 led by seat 50, its keep of mission A1 holding
reports/A1/looks/sign-up/form/review-open-1500.png.

  registry-test.py [-v]
"""

import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import registry  # noqa: E402

PICTURE = os.path.join("sign-up", "form", "review-open-1500.png")


class Remove(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.mkdtemp(prefix="registry-test-")
        self.addCleanup(shutil.rmtree, self.work, True)
        stand_in = patch.object(registry, "WORK", self.work)
        stand_in.start()
        self.addCleanup(stand_in.stop)

    def put(self, nn: str, name: str, text: str = "x") -> str:
        path = os.path.join(self.work, nn, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        return path

    def drive(self) -> None:
        """Driver 30 drives team 50, as its thinker 05 handed it."""
        self.put("30", "autonomous-drive/drive.json", json.dumps({"state": "running", "thinker": "05"}))
        self.put("30", "teams.json", json.dumps({"teams": [{"seat": "50", "name": "pages team"}]}))

    def lead(self) -> None:
        """Lead 50, its record, a kept report and one kept picture."""
        self.put("50", registry.RECORD, "{}")
        self.put("50", "reports/A1/report.md", "# A1")
        self.put("50", os.path.join("reports", "A1", "looks", PICTURE), "png")

    # Guards: a team lead's stop deleting its looks pictures instead of handing them to its driver
    def test_a_leads_stop_hands_its_pictures_to_its_driver(self):
        self.drive()
        self.lead()
        self.put("50", os.path.join("reports", "A2", "looks", "log-in", "form", "password-set-390.png"), "png")
        registry.remove("50")
        self.assertFalse(os.path.exists(os.path.join(self.work, "50")))
        moved = os.path.join(self.work, "30", "looks", "50")
        with open(os.path.join(moved, "A1", PICTURE)) as f:
            self.assertEqual(f.read(), "png")
        self.assertTrue(os.path.isfile(os.path.join(moved, "A2", "log-in", "form", "password-set-390.png")))
        self.assertFalse(os.path.exists(os.path.join(moved, "A1", "report.md")))


if __name__ == "__main__":
    unittest.main()
