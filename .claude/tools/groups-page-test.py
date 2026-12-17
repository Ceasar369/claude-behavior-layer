#!/usr/bin/env python3
"""Reason: the flow I ruled, walked whole. Check Send moves every waiting session between advisors' lists, then types each advisor its one message, and refuses a team split."""

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import follow  # noqa: E402
import registry  # noqa: E402

spec = importlib.util.spec_from_file_location("groups_page_test", os.path.join(HERE, "groups-page.py"))
groups = importlib.util.module_from_spec(spec)
spec.loader.exec_module(groups)

NUMBERS = ("04", "06", "07", "14", "60", "61", "80", "81")
# Advisor 06 holds 07, advisor 14 holds team 60 and drives its lead, advisor 80 holds 04 and 81.
WORLD = {"sessions": {n: {"name": f"{n}-test", "colour": "green"} for n in NUMBERS},
         "advisors": ["06", "14", "80"],
         "lists": {"06": ["07"], "14": ["60", "61"], "80": ["04", "81"]},
         "teams": {"60": ["60", "61"]},
         "tends": {"06": {}, "14": {"60": "drive"}, "80": {}}}


class Send(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.held = {n: {"number": n, "title": f"{n}-test", "session_id": f"sid-{n}"} for n in NUMBERS}
        self.typed = []
        for p in (patch.object(registry, "WORK", work.name),
                  patch.object(registry, "entries", side_effect=lambda: self.held),
                  patch.object(groups, "world", side_effect=lambda: json.loads(json.dumps(WORLD))),
                  patch.object(groups.page, "typable", side_effect=lambda a, ok: ("", {}, f"pane-{a}")),
                  patch.object(groups.panes, "say", side_effect=lambda pane, line: self.typed.append((pane, line)) or True)):
            p.start()
            self.addCleanup(p.stop)
        for a, ns in WORLD["lists"].items():
            os.makedirs(registry.folder(a), exist_ok=True)
            follow.update(a, self.list_of(a), lambda d, ns=ns: d.update({n: follow.identity(n) for n in ns}))

    def list_of(self, a):
        return os.path.join(registry.folder(a), groups.advising.LIST)

    def lists(self):
        return {a: sorted(follow.records(self.list_of(a))) for a in WORLD["lists"]}

    def press(self, moves, messages):
        return groups.take({"act": ["send"], "moves": [json.dumps(moves)], "messages": [json.dumps(messages)]})

    def test_two_moves_land_together_and_each_advisor_gets_one_message(self):
        messages = {"06": "Session 81 and team 60 join your group.", "14": "Team 60 leaves your group, for advisor 06."}
        said = self.press([{"who": ["81"], "to": "06"}, {"who": ["60", "61"], "to": "06"}], messages)
        self.assertEqual(self.lists(), {"06": ["07", "60", "61", "81"], "14": [], "80": ["04"]})
        self.assertEqual(said.run(), "")
        self.assertEqual(self.typed, [("pane-06", messages["06"]), ("pane-14", messages["14"])])

    def test_a_team_member_alone_is_refused_and_nothing_moves(self):
        said = self.press([{"who": ["61"], "to": "06"}], {"06": "Session 61 joins your group."})
        self.assertEqual(said, "Team 60 moves whole, its lead and every session. Nothing was sent.")
        self.assertEqual(self.lists(), {a: sorted(ns) for a, ns in WORLD["lists"].items()})
        self.assertEqual(self.typed, [])


if __name__ == "__main__":
    unittest.main()
