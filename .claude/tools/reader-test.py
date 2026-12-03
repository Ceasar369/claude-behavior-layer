#!/usr/bin/env python3
"""Check the process list 1100 reads through lib/reader.py: `fresh` still
asks ps itself.
"""

import os
import subprocess
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, ".claude", "lib"))
import ports  # noqa: E402
import reader  # noqa: E402


class Processes(unittest.TestCase):
    """The process list, read through a Reader of its own, against ps itself."""

    def setUp(self):
        self.kept = reader.Reader(ports.everything)
        self.kept.once()
        self.kept.started = True

    # Guards: a press typing on a stale process list, since `fresh` stopped asking ps
    def test_fresh_still_asks_ps(self):
        with mock.patch.object(ports, "PROCESSES", self.kept), \
                mock.patch.object(subprocess, "run", wraps=subprocess.run) as ran:
            self.assertIn(os.getpid(), ports.started([os.getpid()], fresh=True))
            self.assertEqual(ran.call_count, 1)


if __name__ == "__main__":
    unittest.main()
