#!/usr/bin/env python3
"""Reason: a bug that really happened. A test's made-up sessions never wipe the lists of who typed each line."""

import os
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import registry  # noqa: E402
import trial  # noqa: E402
import typist  # noqa: E402


class Lists(unittest.TestCase):
    # Guards: 23 December at 15:26, every running session's list wiped by a test's made-up session 51.
    def test_a_line_typed_to_a_made_up_session_leaves_every_running_sessions_list(self):
        with tempfile.TemporaryDirectory() as root, patch.object(registry, "ROOT", root):
            lists = os.path.join(root, ".claude", "state", "typed")
            os.makedirs(lists)
            for name in ("07.jsonl", "08.jsonl"):
                open(os.path.join(lists, name), "w").close()
            with trial.world() as w:
                nn = min(w.held)
                typist.note(nn, "Go on.", "05")
                self.assertEqual([e["by"] for e in typist.into(nn)], ["05"])
            self.assertEqual(sorted(os.listdir(lists)), ["07.jsonl", "08.jsonl"])

    # Guards: a test standing in no made-up folder, reaching the real lists all the same.
    def test_a_test_with_no_made_up_folder_never_reads_the_real_lists(self):
        self.assertNotEqual(os.path.dirname(typist.path("07")), os.path.join(registry.ROOT, ".claude", "state", "typed"))


if __name__ == "__main__":
    unittest.main()
