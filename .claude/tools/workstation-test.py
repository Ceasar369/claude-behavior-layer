#!/usr/bin/env python3
"""Check which ended turns light 1100's white dot: a move asking me, a ring
of Waits naming each other, a ring of the standstill bell. A plain Wait
lights none. Each case is made up, never a real session's."""

import importlib.util
import os
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("workstation_tool_test", os.path.join(HERE, "workstation.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


def lit(moves: dict, ended: dict = None, log: str = "") -> tuple:
    """lights() over made-up red sessions: each one's move, when its turn
    ended, and the bell's log."""
    held = {nn: {"transcript": nn} for nn in moves}
    sessions = {nn: {"colour": "red"} for nn in moves}
    with tempfile.TemporaryDirectory() as state:
        with open(os.path.join(state, tool.standstill.LOG), "w") as f:
            f.write(log)
        with patch.object(tool.standstill, "STATE", state), \
                patch.object(tool.transcripts, "last_said", lambda p: ("", {}, moves[p])), \
                patch.object(tool.transcripts, "closed_at", lambda p: (ended or {}).get(p, "2026-11-29T13:00:00")):
            return tool.lights(held, sessions)


class Lights(unittest.TestCase):
    def test_an_ask_lights(self):
        for move in ("Ruling: agree item 19, on my page.", "Answer: say yes, or correct an item.",
                     "Action: stop this session. Type `/9-session-stop`."):
            self.assertEqual(lit({"05": move}), ({"05"}, set()), move)

    def test_an_action_elsewhere_lights_nothing_here(self):
        for move in ("Action: send my verdicts on session 20's wave 1.", "Action: press Launch on 1100.",
                     "Action: type `/handover-resume 06` in session 02."):
            self.assertEqual(lit({"05": move}), (set(), set()), move)

    def test_a_plain_wait_lights_nothing(self):
        got = lit({"20": "Wait: GitHub's checks finish near 13:14. Their result types here."})
        self.assertEqual(got, (set(), set()), "session 20's red push, 29 November")

    def test_a_wait_on_a_working_session_lights_nothing(self):
        self.assertEqual(lit({"06": "Wait: team 20 builds S6, and session 08 reports next."}), (set(), set()))

    def test_waits_naming_each_other_light_both(self):
        got = lit({"01": "Wait: session 02 speaks next.", "02": "Wait: session 01 answers my report."})
        self.assertEqual(got, (set(), {"01", "02"}))

    def test_a_ring_of_three_lights_all_three(self):
        got = lit({"99": "Wait: session 01 rules it.", "01": "Wait: session 08 reports.",
                   "08": "Wait: session 99 checks.", "04": "Wait: session 99 checks."})
        self.assertEqual(got[1], {"99", "01", "08"}, "04 waits into the ring, but is not in it")

    def test_a_bell_lights_until_the_session_moves(self):
        log = "2026-11-29T13:09:21 standstill of 22 since 13:05: told 20, and my phone\n"
        moves = {"22": "Wait: session 20 checks B2.", "20": "Wait: GitHub's checks."}
        self.assertEqual(lit(moves, log=log)[1], {"20", "22"})
        moved = {"22": "2026-11-29T13:10:00", "20": "2026-11-29T13:10:00"}
        self.assertEqual(lit(moves, ended=moved, log=log)[1], set(), "both moved after the ring")
        quiet = log.replace(", and my phone", "")
        self.assertEqual(lit(moves, log=quiet)[1], {"20", "22"}, "its owner told, my phone not yet")

    def test_a_late_run_lights_nothing(self):
        log = "2026-11-29T13:55:02 late Proof of 18, started 13:54: told 18\n"
        self.assertEqual(lit({"18": "Wait: my proof ends near 13:57."}, log=log), (set(), set()))


if __name__ == "__main__":
    unittest.main()
