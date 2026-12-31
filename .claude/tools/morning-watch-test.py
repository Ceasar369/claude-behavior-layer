#!/usr/bin/env python3
"""Reason: a ruled flow. Check the morning count: a jump told to seat 02, or shown on 1100, and each day kept."""

import contextlib
import datetime
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import clock_watch  # noqa: E402
import page  # noqa: E402

watch = page.tool("morning-watch")
counter = page.tool("morning-count")
YESTERDAY = datetime.date.today() - datetime.timedelta(days=1)


class Told(unittest.TestCase):
    """Made-up numbers, a made-up seat 02, and a made-up folder: nothing real is read, typed or written."""

    def setUp(self):
        self.typed, self.title, self.asked = [], "02-behaviour-lead", 0
        self.today = dict.fromkeys(counter.NAMES, (3, 40))
        state = tempfile.mkdtemp(prefix="morning-watch-")
        self.kept = os.path.join(state, "counts.json")
        before = {(YESTERDAY - datetime.timedelta(days=d)).isoformat(): {"numbers": dict.fromkeys(counter.NAMES, [3, 40])}
                  for d in range(1, 8)}
        with open(self.kept, "w") as f:
            json.dump(before, f)

        def numbers(day):
            self.asked += 1
            return self.today
        quiet = {name: (lambda start, end: []) for name in
                 ("checks", "deploys", "servers", "pings", "published", "gone", "stopped", "stalls")}
        for target, name, stand_in in (
                (clock_watch, "STATE", state), (counter, "count", numbers),
                (watch.registry, "entries", lambda: {"02": {"title": self.title}}),
                (watch.stall_alarm, "tell", lambda what, seat, line: self.typed.append((seat, line)) or True),
                *((watch, k, v) for k, v in quiet.items())):
            patch = mock.patch.object(target, name, stand_in)
            patch.start()
            self.addCleanup(patch.stop)

    def look(self) -> str:
        with contextlib.redirect_stdout(io.StringIO()) as out:
            clock_watch.look("morning", watch.seek)
        print(f"\n{self.id().split('.')[-1]}\n  typed: {self.typed}\n  1100: {[f['lines'] for f in clock_watch.findings()]}")
        return out.getvalue()

    def test_a_jump_is_typed_once_to_my_behaviour_lead(self):
        self.today = {**self.today, counter.GAPS: (37, 279)}
        self.look()
        self.look()
        self.assertEqual([seat for seat, _ in self.typed], ["02"])
        self.assertIn("37 saves opening a missing-file gap, usually 3", self.typed[0][1])
        self.assertNotIn("\n", self.typed[0][1])
        self.assertEqual(clock_watch.findings(), [])
        self.assertEqual(self.asked, 1)

    def test_a_jump_waits_on_1100_when_seat_02_is_another(self):
        self.title = "02-data-thinker"
        self.today = {**self.today, counter.WAITED: (47.5, None)}
        self.look()
        self.assertEqual(self.typed, [])
        self.assertIn("47.5 hours waited in the test line, usually 3", json.dumps(clock_watch.findings()))

    def test_a_jump_shows_before_what_broke(self):
        self.title = "02-data-thinker"
        self.today = {**self.today, counter.GAPS: (37, 279)}
        with mock.patch.object(watch, "servers", lambda start, end: [f"Server {i} is down." for i in range(6)]):
            self.look()
        self.assertIn("37 saves", clock_watch.findings()[0]["lines"][0])

    def test_unreadable_numbers_hide_nothing_that_broke(self):
        with open(self.kept, "w") as f:
            f.write('{"2026')
        with mock.patch.object(watch, "servers", lambda start, end: ["A server is down."]):
            self.look()
        self.assertIn("A server is down.", clock_watch.findings()[0]["lines"])

    def test_the_first_morning_counts_the_week_before_too(self):
        os.remove(self.kept)
        self.look()
        self.assertEqual((self.asked, self.typed), (8, []))

    def test_no_jump_says_nothing_and_keeps_the_day(self):
        self.today = {**self.today, counter.GAPS: (7, 279)}
        self.assertIn("Nothing found.", self.look())
        self.assertEqual((self.typed, clock_watch.findings()), ([], []))
        with open(self.kept) as f:
            self.assertEqual(json.load(f)[YESTERDAY.isoformat()]["numbers"][counter.GAPS], [7, 279])


if __name__ == "__main__":
    unittest.main()
