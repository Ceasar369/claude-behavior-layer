#!/usr/bin/env python3
"""Check lib/reader.py: `fresh` still asks macOS itself, and a blank reader never holds a first draw."""

import os
import subprocess
import sys
import threading
import time
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, ".claude", "lib"))
import ports  # noqa: E402
import reader  # noqa: E402


class Processes(unittest.TestCase):
    """The process list, read through a Reader of its own, against macOS now."""

    def setUp(self):
        self.kept = reader.Reader(ports.everything)
        self.kept.once()
        self.kept.started = True

    # Guards: a press typing on a stale process list, since `fresh` stopped asking macOS
    def test_fresh_sees_what_the_kept_list_misses(self):
        late = subprocess.Popen(["/bin/sleep", "30"])
        with mock.patch.object(ports, "PROCESSES", self.kept):
            self.assertEqual([late.pid in ports.started([late.pid], fresh=fresh) for fresh in (False, True)], [False, True])
        late.kill()
        os.waitid(os.P_PID, late.pid, os.WEXITED | os.WNOWAIT)
        self.assertEqual([ports.alive(late.pid), ports.alive(1), late.wait()], [False, True, -9])


class Blank(unittest.TestCase):
    """A slow read, as GitHub's checks are, through a started Reader given a blank."""

    # Guards: every 1100 page waiting seconds after a restart, behind the draw reading GitHub
    def test_no_draw_waits_for_the_first_read(self):
        release, told = threading.Event(), []
        slow = reader.Reader(lambda: release.wait(5) and {"sha": "green"}, every=60, blank={})
        with mock.patch.object(reader, "MOVED", [lambda: told.append(1)]):
            slow.start()
            began = time.monotonic()
            self.assertEqual(slow.last(), {})
            self.assertLess(time.monotonic() - began, 0.5)
            release.set()
            for _ in range(50):
                if told:
                    break
                time.sleep(0.05)
            self.assertEqual(slow.last(), {"sha": "green"})
            self.assertEqual(told, [1])


if __name__ == "__main__":
    unittest.main()
