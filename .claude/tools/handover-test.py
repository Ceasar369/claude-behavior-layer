#!/usr/bin/env python3
"""Check a handed-over seat's successor message: a team lead's seat, holding a plan, runs session-successor."""

import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))

import handover  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
