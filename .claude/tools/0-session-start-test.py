#!/usr/bin/env python3
"""Check a seat's claim never deletes the work its folder holds.

A claim on a seat whose folder holds work refuses, and changes nothing.
"""

import importlib.util
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(CLAUDE, "lib"))
import hook  # noqa: E402
import registry  # noqa: E402


def load(name: str):
    spec = importlib.util.spec_from_file_location(name.replace("-", "_"), os.path.join(CLAUDE, "hooks", f"{name}.py"))
    found = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(found)
    return found


start = load("0-session-start")


class Done(Exception):
    pass


class Words(list):
    def first(self) -> str:
        return self[0] if self else ""


def said(event: dict, *words: str) -> Words:
    got = Words(words)
    got.event = event
    return got


class SeatWork(unittest.TestCase):
    """A sessions folder of its own. Seat 01's old session no longer runs,
    and its folder holds its work, as seat 01's did at 11:51."""

    def setUp(self):
        self.top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.top)
        self.work = os.path.join(self.top, "sessions")
        for name, value in (("WORK", self.work), ("ROOT", self.top)):
            p = mock.patch.object(registry, name, value, create=True)
            p.start()
            self.addCleanup(p.stop)
        quiet = [
            (registry, "claude_records", lambda *a, **k: {}),
            (start.panes, "say", lambda *a, **k: True),
            (start.panes, "me", lambda: ""),
            (start.plans, "claim", lambda *a, **k: None),
            (start.serve, "forget", lambda *a, **k: None),
        ]
        for target, name, value in quiet:
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)
        self.seat("01", "old-advisor-session", "01-advisor")
        for name, text in (("report.md", "My report.\n"), ("teams.json", "{}\n"),
                           ("waves/wave-1.md", "# Wave 1\n"), ("waves/wave-7.md", "# Wave 7\n"),
                           ("handovers/1.md", "# 01-advisor\n"), ("transcript-01.md", "turns\n")):
            self.write("01", name, text)

    def seat(self, number: str, session_id: str, title: str, **more) -> None:
        os.makedirs(registry.folder(number), exist_ok=True)
        with open(os.path.join(registry.folder(number), registry.RECORD), "w") as f:
            json.dump({"number": number, "title": title, "session_id": session_id, "pid": 0, **more}, f)

    def record(self, number: str) -> str:
        with open(os.path.join(registry.folder(number), registry.RECORD)) as f:
            return json.load(f)["session_id"]

    def write(self, number: str, name: str, text: str) -> None:
        path = os.path.join(registry.folder(number), name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def listing(self, root: str) -> list:
        return sorted(os.path.relpath(os.path.join(b, n), root) for b, _, ns in os.walk(root) for n in ns)

    def run_hook(self, module, words: Words) -> str:
        with mock.patch.object(hook, "words", lambda trigger: words), \
                mock.patch.object(hook, "done", mock.Mock(side_effect=lambda line, end=False: (_ for _ in ()).throw(Done(line)))):
            hook.answering = "PreToolUse"
            with self.assertRaises(Done) as got:
                module.main()
        return str(got.exception)

    # Guards: a claim on a held seat deleting the work its folder holds
    def test_a_claim_on_a_seat_holding_work_deletes_nothing(self):
        before = self.listing(registry.folder("01"))
        line = self.run_hook(start, said({"session_id": "new-session", "cwd": self.top}, "01", "advisor"))
        self.assertEqual(self.listing(registry.folder("01")), before)
        self.assertIn("Nothing was deleted", line)
        self.assertIn("01 keep", line)
        self.assertEqual(self.record("01"),
                         "old-advisor-session")

    # Guards: a take-over of a seat losing the work its folder holds
    # Guards: on 3 December seat 40's team plan waited in its own folder, unclaimed.
    def test_a_claim_of_a_seat_its_teams_plan_waits_in_keeps_the_plan_whole(self):
        for name, text in (("planned", "01\n"), ("stages.json", '{"stages": []}\n'), ("launch.json", '{"rows": []}\n'),
                           ("missions/A1-one.md", "# A1\n"), ("night.md", "Night.\n")):
            self.write("40", name, text)
        registry.reserve("40")
        before = [n for n in self.listing(registry.folder("40")) if n != registry.RESERVED]
        line = self.run_hook(start, said({"session_id": "new-session", "cwd": self.top}, "40", "night", "two"))
        self.assertNotIn("Nothing was", line)
        self.assertEqual(self.record("40"), "new-session")
        after = self.listing(registry.folder("40"))
        self.assertEqual([n for n in before if n not in after], [])
        with open(os.path.join(registry.folder("40"), "missions", "A1-one.md")) as f:
            self.assertEqual(f.read(), "# A1\n")

    def test_a_claim_taking_the_seat_over_keeps_its_work(self):
        before = self.listing(registry.folder("01"))
        with mock.patch.object(start, "end", lambda record: True):
            line = self.run_hook(start, said({"session_id": "new-session", "cwd": self.top}, "01", "keep"))
        self.assertIn("successfully took over 01-advisor", line)
        self.assertEqual(self.record("01"), "new-session")
        self.assertEqual(self.listing(registry.folder("01")), before)

    # Guards: seats 33 and 34, launched, then running this hook themselves: their records lost who launched them
    def test_a_session_claiming_its_own_number_again_keeps_who_launched_it(self):
        self.seat("31", "mission-session", "31-drive-chain", by="30")
        self.run_hook(start, said({"session_id": "mission-session", "cwd": self.top}, "31", "drive", "chain"))
        with open(os.path.join(registry.folder("31"), registry.RECORD)) as f:
            self.assertEqual(json.load(f).get("by"), "30")


if __name__ == "__main__":
    unittest.main(verbosity=2)
