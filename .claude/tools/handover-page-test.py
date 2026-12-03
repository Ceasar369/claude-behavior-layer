#!/usr/bin/env python3
"""Check the handover page's refusals: a press under way, or one whose pane
is refused, starts nothing."""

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
    def test_a_press_under_way_is_refused(self):
        for step in tool.PRESSED:
            self.assertEqual(self.press(step, {}),
                             ("A handover of session 05 is already under way. Nothing was typed.", False, False))

    # Guards: a handover typing into a pane that must not be typed into.
    def test_a_refused_pane_starts_nothing(self):
        self.assertEqual(self.press("", {"act": ["handover"]}, tool.pressed), ("Session 05 has no pane.", True, False))


if __name__ == "__main__":
    unittest.main()
