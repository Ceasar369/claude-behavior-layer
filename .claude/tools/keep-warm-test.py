#!/usr/bin/env python3
"""Check the keep-warm line is never typed at a dialog, and never takes a prompt of mine out of the record, on made-up sessions, never a real seat."""

import json
import os
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
CLAUDE = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(CLAUDE, "lib"))
import finish  # noqa: E402
import page  # noqa: E402
import panes  # noqa: E402
import registry  # noqa: E402
import transcripts  # noqa: E402
import warm  # noqa: E402

NOW = 1_800_000_000.0
MIN = 60
SID = "aaaaaaaa-0000-0000-0000-000000000010"


class World(unittest.TestCase):
    """One made-up session, 10, its transcript written by each test."""

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.path = os.path.join(self.work.name, f"{SID}.jsonl")
        self.held = {"10": {"number": "10", "title": "10-test", "session_id": SID, "transcript": self.path,
                            "account": "1"}}
        self.live = {SID: {"status": "idle", "pid": 1, "startedAt": 0}}
        self.records = []
        os.makedirs(os.path.join(self.work.name, "10"))
        for p in (patch.object(registry, "WORK", self.work.name),
                  patch.object(registry, "entries", side_effect=lambda: self.held),
                  patch.object(registry, "claude_records", side_effect=lambda fresh=False: self.live),
                  patch.object(warm, "STATE", os.path.join(self.work.name, "keep-warm"))):
            p.start()
            self.addCleanup(p.stop)

    def say(self, kind: str, at: float, **more) -> None:
        n = len(self.records)
        self.records.append({"type": kind, "sessionId": SID, "uuid": f"u{n}", "parentUuid": f"u{n - 1}" if n else None,
                             "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(at)), **more})
        with open(self.path, "w") as f:
            f.write("".join(json.dumps(r) + "\n" for r in self.records))

    def mine(self, text: str, at: float) -> None:
        self.say("user", at, message={"role": "user", "content": text}, origin={"kind": "human"})

    def its(self, text: str, at: float) -> None:
        self.say("assistant", at, message={"role": "assistant", "model": "claude-opus-5-5",
                                           "content": [{"type": "text", "text": text}],
                                           "usage": {"input_tokens": 9, "cache_read_input_tokens": 120000}})
        self.say("system", at + 1, subtype="turn_duration", durationMs=900)

    def turn(self, at: float) -> None:
        """A real turn: my prompt, then its answer asking me a ruling."""
        self.mine("Build it.", at)
        self.its("Built.\n\n**Your move**\n\nRuling: keep the port.", at + 5)


class NobodysTurn(World):
    # Guards: a prompt of mine dropped from the record along with an unanswered keep-warm line.
    def test_a_prompt_of_mine_after_a_line_never_answered_is_kept(self):
        self.turn(NOW)
        self.mine(warm.LINE, NOW + 50 * MIN)
        self.mine("Go on.", NOW + 51 * MIN)
        self.its("Going.", NOW + 52 * MIN)
        said = transcripts.turns(self.path, "10")
        self.assertEqual([t[2] for t in said[-2:]], [["Go on."], ["Going."]])


class Typing(World):
    def setUp(self):
        super().setUp()
        self.typed = []
        for p in (patch.object(page, "typable", side_effect=lambda nn, ok: ("", self.held[nn], "pane-10")),
                  patch.object(panes, "say", side_effect=lambda pane, line: self.typed.append((pane, line)) or True),
                  patch.object(finish, "past", return_value=False)):
            p.start()
            self.addCleanup(p.stop)

    # Guards: the timer's line typed into a dialog, answering it.
    def test_a_session_held_by_a_dialog_gets_none(self):
        self.turn(NOW)
        self.live[SID]["status"] = "waiting"
        self.assertEqual(warm.once({}, NOW + 51 * MIN), [])


if __name__ == "__main__":
    unittest.main()
