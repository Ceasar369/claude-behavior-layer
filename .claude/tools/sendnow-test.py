#!/usr/bin/env python3
"""Check lib/sendnow.py holds its send-now key while a prompt shows in the pane, and presses it once the prompt goes."""

import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import panes  # noqa: E402
import registry  # noqa: E402
import sendnow  # noqa: E402

SID = "aaaaaaaa-0000-0000-0000-000000000007"
LINE = "Session 13, my driver, reports that the hold is three days."


class HoldTest(unittest.TestCase):
    """A session works in pane P07, a Bash call running and my line queued behind it."""

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        path = os.path.join(self.work.name, "07.jsonl")
        with open(path, "w") as f:
            for r in ({"type": "assistant", "message": {"content": [
                          {"type": "tool_use", "id": "t1", "name": "Bash", "input": {}}]}},
                      {"type": "queue-operation", "operation": "enqueue", "content": LINE}):
                f.write(json.dumps(r) + "\n")
        self.statuses, self.pressed = [], []
        record = {"number": "07", "pane": "P07", "session_id": SID, "transcript": path}
        for p in (patch.object(registry, "entries", return_value={"07": record}),
                  patch.object(registry, "claude_records", side_effect=self.records),
                  patch.object(panes, "press", side_effect=lambda at, *keys: self.pressed.append(
                      (at, keys, self.statuses[0])) or True),
                  patch.object(sendnow, "NOW", 0), patch.object(sendnow, "LOOK", 0)):
            p.start()
            self.addCleanup(p.stop)

    def records(self, fresh=False):
        """Claude Code's status for that session, each read taking the next, the last kept."""
        now = self.statuses[0] if len(self.statuses) == 1 else self.statuses.pop(0)
        return {SID: {"status": now, "pid": 107}}

    def later(self):
        if run := sendnow.after("P07", LINE):
            run.join()
        return self.pressed

    # Guards: a line queued into a working session reached it while a permission prompt showed, and
    # answered that prompt.
    def test_a_queued_line_waits_for_the_prompt_to_go(self):
        # Working when typed, then a prompt shows for two reads, then it goes: the key comes after it, never into it.
        self.statuses[:] = ["busy", "waiting", "waiting", "busy"]
        self.assertEqual(self.later(), [("P07", ("send-now",), "busy")])
        # A prompt that never goes: nothing is pressed, and the line stays unsent.
        self.pressed.clear()
        self.statuses[:] = ["busy", "waiting"]
        with patch.object(sendnow, "HOLD", 0.1):
            self.assertEqual(self.later(), [])


if __name__ == "__main__":
    unittest.main()
