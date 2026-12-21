#!/usr/bin/env python3
"""Reason: data. Check unused-watch.py never lists what a running session, band 00 or an open program uses."""

import json
import os
import sys
import tempfile
import time
import types
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import clock_watch  # noqa: E402
import page  # noqa: E402

watch = page.tool("unused-watch")


class Unused(unittest.TestCase):
    def setUp(self):
        root = tempfile.mkdtemp(prefix="unused-watch-")
        project, old = os.path.join(root, "Job"), int(time.time()) - 4 * 3600
        self.old = old
        for name in ("Job", "Job-build-07", "Job-fix-17", "Job-build-old", "Other-build-07"):
            os.makedirs(os.path.join(root, name))
            os.utime(os.path.join(root, name), (old, old))
        os.makedirs(os.path.join(root, "Job-build-09"))  # made now, for a session still opening
        rows = [("s07_console", old, 0), ("s17_console", old, 0), ("s07_machine", old, 1), ("gate_ab_machine", old, 0),
                ("gate_cd_machine", int(time.time()), 0), ("main", old, 0)]
        said = types.SimpleNamespace(returncode=0, stderr="", stdout="".join("\t".join(map(str, r)) + "\n" for r in rows))
        for target, name, stand_in in (
                (watch.registry, "ROOT", project), (watch.launch, "live", lambda: {"17"}),
                (watch.ports, "listeners", lambda: {p: 1 for p in (4107, 4117, 4100, 5432, 63000)}),
                (watch.subprocess, "run", lambda *a, **k: said), (clock_watch, "STATE", os.path.join(root, "state"))):
            patch = mock.patch.object(target, name, stand_in)
            patch.start()
            self.addCleanup(patch.stop)

    # Guards: a session I press on a list naming live work, which it then deletes.
    def test_only_what_nothing_uses_is_listed(self):
        self.assertEqual(watch.seek()["things"], ["4107", "Job-build-07", "s07_console", "gate_ab_machine"])

    # Guards: a list I dismissed shown again every 3 hours; a new leftover hidden by that dismissal; a second press
    # starting a second session.
    def test_a_dismissal_holds_until_something_new_joins(self):
        clock_watch.look("unused", watch.seek)
        self.assertEqual(len(clock_watch.findings()), 1)
        clock_watch.act("unused", "dismiss")
        clock_watch.look("unused", watch.seek)
        self.assertEqual(clock_watch.findings(), [])
        os.makedirs(watch.registry.ROOT + "-fix-08")
        os.utime(watch.registry.ROOT + "-fix-08", (self.old, self.old))
        clock_watch.look("unused", watch.seek)
        started = []
        with mock.patch.object(clock_watch, "wake", lambda found: started.append(found["id"]) or "Session 09 started on it."):
            clock_watch.act("unused", "wake")
            self.assertIn("already closed", clock_watch.act("unused", "wake"))
        self.assertEqual(started, ["unused"])
        self.assertIn("Session 09", json.dumps(clock_watch.findings()))

    # Guards: a watch that fails reading as calm.
    def test_a_failed_look_shows(self):
        def broken():
            raise RuntimeError("the databases cannot be read")
        clock_watch.look("unused", broken)
        self.assertIn("the databases cannot be read", clock_watch.findings()[0]["line"])


if __name__ == "__main__":
    unittest.main()
