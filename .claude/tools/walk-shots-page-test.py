#!/usr/bin/env python3
"""Check walk-shots-page.py: the tab lists each picture a session's own walk/ keeps,
a driver's after its drive's pictures. A folder of its own, never a real seat."""

import importlib.util
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import registry  # noqa: E402

spec = importlib.util.spec_from_file_location("walk_shots_page_test", os.path.join(HERE, "walk-shots-page.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


class OwnPictures(unittest.TestCase):
    """Session 13, my driver, saved its deploy's pictures where its tab never read."""

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        p = patch.object(registry, "WORK", self.work.name)
        p.start()
        self.addCleanup(p.stop)

    def put(self, nn: str, rel: str) -> None:
        """One picture in session NN's folder."""
        path = os.path.join(self.work.name, nn, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(b"png")

    # Guards: a deploy's picture saved in walk/ shows on any session's tab.
    def test_a_session_shows_its_own_walk_pictures(self):
        self.put("13", "walk/deploy/2026-11-27-1924/windows/1-login-window-phone.png")
        with patch.object(tool, "teams", return_value=[]):
            got = tool.shots("13")
        self.assertEqual([s["name"] for s in got], ["1-login-window-phone"])
        self.assertEqual(got[0]["journey"], "Windows")

    # Guards: a driver's own pictures follow its drive's, under their own heading.
    def test_a_driver_shows_its_own_after_its_drives(self):
        self.put("13", "walk/deploy/2026-11-27-1924/windows/1-login-window-phone.png")
        look = {"j": "20/sign-up", "team": "20 · build", "journey": "sign-up", "name": "form · open · 1500",
                "time": "", "at": 0, "file": "", "rep": False}
        with patch.object(tool, "teams", return_value=[("20", "20 · build")]), \
             patch.object(tool, "pictures", return_value=[look]):
            got = tool.shots("13")
        self.assertEqual([s["team"] for s in got], ["20 · build", tool.OWN])
        self.assertEqual(got[1]["name"], "1-login-window-phone")


if __name__ == "__main__":
    unittest.main(verbosity=1)
