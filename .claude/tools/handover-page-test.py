#!/usr/bin/env python3
"""Checks the handover page: a refused press starts nothing, and a full seat nobody drives hands itself over."""

import importlib.util
import os
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("handover_page_test", os.path.join(HERE, "handover-page.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


class Presses(unittest.TestCase):
    def press(self, step: str, form: dict, take=None):
        with patch.object(tool.handover, "progress", return_value={"step": step}), \
                patch.object(tool.page, "typable", return_value=("Session 05 has no pane.", {}, "")) as typable, \
                patch.object(tool, "spawn") as spawn:
            said = (take or tool.take)("05", form)
        return said, typable.called, spawn.called

    # Guards: a second press starting a second handover, typing into the session mid-handover.
    # Guards: a handover typing into a pane that must not be typed into.
    def test_a_press_under_way_or_a_refused_pane_starts_nothing(self):
        for step in tool.PRESSED:
            self.assertEqual(self.press(step, {}),
                             ("A handover of session 05 is already under way. Nothing was typed.", False, False))
        self.assertEqual(self.press("", {"act": ["handover"]}, tool.pressed), ("Session 05 has no pane.", True, False))

    def look(self, title: str = "05-work", typed: list = (), kind: str = "idle", word: str = "idle", pct: int = 61,
             step: str = "", driver: str = "", drives: bool = False) -> list:
        """One look of 1100's over seat 05 alone: the seats it begins to hand over."""
        mine = {"title": title, "session_id": "s05", "transcript": ""}
        with patch.object(tool.registry, "entries", return_value={"05": mine}), \
                patch.object(tool.registry, "claude_records", return_value={"s05": {}}), \
                patch.object(tool.handover, "progress", return_value={"step": step} if step else {}), \
                patch.object(tool.context, "percent", return_value=pct), \
                patch.object(tool.context, "threshold", return_value=60), \
                patch.object(tool.successor, "driven", return_value=driver), \
                patch.object(tool.successor, "driving", return_value=drives), \
                patch.object(tool.drive, "held", return_value=False), \
                patch.object(tool.page, "live_state", return_value=(word, "red", "")), \
                patch.object(tool.finish, "read", return_value={"kind": kind}), \
                patch.object(tool.typist, "mine_since", return_value=list(typed)), \
                patch.object(tool, "take", return_value="") as take:
            got = tool.unpressed()
        self.assertEqual(take.called, bool(got))
        return got

    # The flow I ruled: a full session hands itself over with no press, once I pause there.
    def test_a_full_seat_hands_itself_over_once_i_pause(self):
        self.assertEqual(self.look(), ["05"])
        for waits in ({"typed": [("19:30", "Go on.")]}, {"pct": 59}, {"driver": "10"}, {"drives": True},
                      {"word": "working"}, {"kind": "done"}, {"step": "failed"}, {"title": "05-advisor"}):
            self.assertEqual(self.look(**waits), [], waits)


if __name__ == "__main__":
    unittest.main()
