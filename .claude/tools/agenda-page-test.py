#!/usr/bin/env python3
"""Reason: data lost. Check my agenda's page draws every item I put there, each with its Mine line, in its phase."""

import os
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import agenda  # noqa: E402
import page  # noqa: E402

tool = page.tool("agenda-page")

TOPIC = agenda.NAMES[0]
PHASES = agenda.PHASES or ("",)


class Page(unittest.TestCase):
    """One item in each phase; the last carries a Mine line."""

    def setUp(self):
        root = tempfile.mkdtemp(prefix="agenda-page-test-")
        self.addCleanup(shutil.rmtree, root)
        self.folder = os.path.join(root, "agenda")
        p = patch.object(tool, "FOLDER", self.folder)
        p.start()
        self.addCleanup(p.stop)
        for n, phase in enumerate(PHASES):
            agenda.add(self.folder, f"Raise wall {n}", [TOPIC], phase=phase,
                       note=f"What: Do, medium: raise wall {n}." + ("\nMine: pick its colour." if n == len(PHASES) - 1 else ""))

    # Guards: an item of mine missing from the page, or its Mine mark lost.
    def test_every_item_draws_in_its_phase_with_its_mine_line(self):
        w = tool.world()
        self.assertEqual(sorted((it["title"], it["phase"], it["mine"]) for it in w["items"]),
                         [(f"Raise wall {n}", phase, "pick its colour." if n == len(PHASES) - 1 else "")
                          for n, phase in enumerate(PHASES)])
        drawn = tool.drawn()
        for n in range(len(PHASES)):
            self.assertIn(f"Raise wall {n}", drawn)


if __name__ == "__main__":
    unittest.main()
