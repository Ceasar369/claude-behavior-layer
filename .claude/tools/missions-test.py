#!/usr/bin/env python3
"""Check lib/missions.py's launched(): a transcript's lines are read once each."""

import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, ".claude", "lib"))
import missions  # noqa: E402
import registry  # noqa: E402


def said(text: str) -> str:
    return json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n"


class Launched(unittest.TestCase):
    """A session's transcript, growing as it works."""

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.path = os.path.join(self.dir, "s.jsonl")
        self.held = {"05": {"transcript": self.path}}
        with open(self.path, "w") as f:
            f.write(said("Start this session.") * 200)

    def opens(self, calls: int) -> int:
        """How many times `calls` asks of launched() open the transcript."""
        real = open
        with mock.patch("builtins.open", side_effect=real) as opened:
            for _ in range(calls):
                missions.launched("05", self.held)
        return sum(1 for c in opened.call_args_list if c.args[0] == self.path)

    # Guards: 1100's Teams tab parsing every line of a transcript on every look
    def test_each_line_read_once(self):
        self.assertEqual(self.opens(3), 1)
        with open(self.path, "a") as f:
            f.write(said("Read your mission, .claude/state/sessions/10/extra/missions/E6-close.md, then work."))
        self.assertEqual(missions.launched("05", self.held),
                         os.path.join(registry.WORK, "10/extra/missions/E6-close.md"))
        with open(self.path, "a") as f:
            f.write(said("Read your mission, .claude/state/sessions/10/extra/missions/E7-later.md, then work."))
        self.assertEqual(self.opens(3), 0)
        self.assertEqual(missions.launched("05", self.held),
                         os.path.join(registry.WORK, "10/extra/missions/E6-close.md"))


    # Guards: a successor whose mission was lost at the handover, so its checklist was looked for in another file.
    def test_a_successor_works_what_its_first_session_was_launched_on(self):
        ask = "Read your mission, .claude/state/sessions/10/extra/missions/E6-close.md, whole. Done when: it holds."
        first = os.path.join(self.dir, "first.jsonl")
        with open(first, "w") as f:
            f.write(said(ask))
        with mock.patch.object(missions.transcripts, "handed", return_value=[first]):
            self.assertEqual(missions.launched("05", self.held), os.path.join(registry.WORK, "10/extra/missions/E6-close.md"))
            self.assertEqual(missions.first_ask("05", self.held), ask)


if __name__ == "__main__":
    unittest.main()
