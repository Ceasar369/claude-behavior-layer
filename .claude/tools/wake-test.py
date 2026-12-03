#!/usr/bin/env python3
"""Check what reads a session green once its turn is over: lib/wake.py's
launched(), only while the launch it asked me for boots, and pushed(),
while its push's tests run. No pane, no session."""

import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib"))
import page  # noqa: E402
import wake  # noqa: E402

REC = {"pid": 1, "status": "idle"}
MINE = {"number": "10", "transcript": "t.jsonl"}


def launched(rows: list, said: str = "Action: press Launch on 1100.") -> bool:
    """launched() for a session whose turn ended on `said`, its launch page holding `rows`."""
    with mock.patch.object(wake, "over", return_value=True), \
         mock.patch.object(wake.transcripts, "last_said", return_value=("", "", said)), \
         mock.patch.object(wake.launch, "read", return_value=rows):
        return wake.launched(REC, MINE)


class GreenOnlyWhileBooting(unittest.TestCase):
    """Session 10 read green for an hour after my press, with nothing of its own running."""

    # Guards: a launch still booting reads green.
    def test_a_booting_row_reads_working(self):
        self.assertTrue(launched([{"status": "booting"}]))

    # Guards: once its launch claimed its seat, the session reads red.
    def test_no_row_left_reads_idle(self):
        self.assertFalse(launched([]))

    # Guards: a row I never pressed still waits on me.
    def test_an_unpressed_row_reads_idle(self):
        self.assertFalse(launched([{"status": "booting"}, {"status": "ready"}]))

    # Guards: only a move asking for my Launch press reads green.
    def test_another_action_reads_idle(self):
        self.assertFalse(launched([{"status": "booting"}], "Action: send my verdicts."))


# A push's two runs, as ps shows them: both under launchd, never under their session.
WATCH = (500, 1, "/opt/homebrew/Python.app/Contents/MacOS/Python /p/.claude/tools/push-watch.py a1b2c3d4 10 PANE code")
PROOF = (600, 1, "node code/checks/proof.ts --after-push")


def colour(procs: list, standing: dict = {}, said: str = "Wait: GitHub's checks end, unknown.", github: dict = {}) -> str:
    """Session 10's colour, Claude pid 1, its turn ended on `said`, while `procs` run, a proof stands as `standing`,
    and GitHub last answered `github` of its push."""
    tab = page.tool("tests-page")
    with mock.patch.object(wake, "table", return_value=procs), \
         mock.patch.object(wake.ports.PROCESSES, "running", return_value=True), \
         mock.patch.object(tab, "pushes", return_value={"10": github} if github else {}), \
         mock.patch.object(wake.registry, "browsers", return_value=[]), \
         mock.patch.object(tab, "standings", return_value=[standing] if standing else []), \
         mock.patch.object(wake.transcripts, "last_said", return_value=("", "", said)):
        return page.live_state(REC, MINE)[1]


class GreenWhileItsPushIsTested(unittest.TestCase):
    """Session 30 read red for ten minutes while GitHub tested its push."""

    # Guards: GitHub's checks on its push, watched for it, read green.
    def test_its_watched_checks_read_working(self):
        self.assertEqual(colour([WATCH]), "green")

    # Guards: GitHub's checks ended, its watch yet to hear it, reads red. GitHub's
    # list missed session 30's push, so its watch ran on after a red end.
    def test_ended_checks_read_idle(self):
        ended = {"sha": "a1b2c3d4", "said": "", "running": 0, "red": 3, "checks": [{}]}
        self.assertEqual(colour([WATCH], github=ended), "red")

    # Guards: a check running, none named yet, another push's end, or GitHub silent: green.
    def test_unended_checks_read_working(self):
        for github in ({"sha": "a1b2c3d4", "said": "", "running": 1, "checks": [{}]},
                       {"sha": "a1b2c3d4", "said": "", "running": 0, "checks": []},
                       {"sha": "e5f6a7b8", "said": "", "running": 0, "checks": [{}]},
                       {"sha": "a1b2c3d4", "said": "GitHub does not answer", "running": 0}):
            self.assertEqual(colour([WATCH], github=github), "green", github)

    # Guards: the proof its push started reads green.
    def test_its_pushs_proof_reads_working(self):
        self.assertEqual(colour([PROOF], {"pid": 600, "above": [1], "steps": []}), "green")

    # Guards: both over, it waits on me.
    def test_nothing_left_reads_idle(self):
        self.assertEqual(colour([]), "red")

    # Guards: a standing whose proof died, its pid another program's, reads red.
    def test_a_dead_proof_reads_idle(self):
        self.assertEqual(colour([(600, 1, "node server.ts")], {"pid": 600, "above": [1], "steps": []}), "red")

    # Guards: another session's push never greens this one.
    def test_anothers_push_reads_idle(self):
        other = (500, 1, WATCH[2].replace(" 10 ", " 11 "))
        self.assertEqual(colour([other, PROOF], {"pid": 600, "above": [2], "steps": []}), "red")

    # Guards: a move asking me waits on me, its push tested or not.
    def test_an_ask_reads_idle(self):
        self.assertEqual(colour([WATCH], said="Ruling: keep the plan."), "red")


if __name__ == "__main__":
    unittest.main(verbosity=1)
