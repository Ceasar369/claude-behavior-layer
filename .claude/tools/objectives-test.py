#!/usr/bin/env python3
"""Check objectives.py: a line that is no lock-in marks no objective.

On lib/trial.py's made-up folder, session 11 runs mission A1 of session
10's plan. A1's objectives are session 24's, unmarked: a Run line, then a
Yours line waiting on my lock-in. A line asking a change leaves them as
they were.

  objectives-test.py
"""

import importlib.util
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import trial  # noqa: E402

spec = importlib.util.spec_from_file_location("objectives", os.path.join(os.path.dirname(os.path.abspath(__file__)), "objectives.py"))
objectives = importlib.util.module_from_spec(spec)
spec.loader.exec_module(objectives)

# Session 24's objectives, as its mission held them before my lock-in.
OPEN = """# A1 — trial work · objectives

- [ ] The Help screen's look is locked in, one version kept.
  Run: `ls code/prototypes/src/routes/member-help/ | grep -c "^g"` → `1`

- [ ] I locked that version in.
  Yours: my lock-in, in this session's prototype rounds on 1100
"""


class LockIn(unittest.TestCase):

    def setUp(self):
        world = trial.world()
        self.w = world.__enter__()
        self.addCleanup(world.__exit__, None, None, None)
        self.path = self.w.put("10", "missions/A1-objectives.md", OPEN)

    def read(self) -> str:
        with open(self.path) as f:
            return f.read()

    # Guards: an objective silently recorded as my lock-in when my line asked a change.
    def test_a_line_asking_a_change_marks_nothing(self):
        self.assertEqual(objectives.lock_in("11", "g1/v1 — make it denser"), "That line is no lock-in. Nothing was marked.")
        self.assertEqual(self.read(), OPEN)


if __name__ == "__main__":
    unittest.main()
