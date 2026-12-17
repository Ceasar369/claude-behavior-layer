#!/usr/bin/env python3
"""Check what reads a session green once its turn is over: launched(), pushed() and testing() of lib/wake.py."""

import json
import os
import sys
import tempfile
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
    """A session read green for an hour after my press, with nothing of its own running."""

    # Guards: a launch still booting reads green; once its launch claimed its seat, the
    # session reads red; a row I never pressed still waits on me; only a move asking for
    # my Launch press reads green.
    def test_green_only_while_its_pressed_launch_boots(self):
        self.assertTrue(launched([{"status": "booting"}]))
        self.assertFalse(launched([]))
        self.assertFalse(launched([{"status": "booting"}, {"status": "ready"}]))
        self.assertFalse(launched([{"status": "booting"}], "Action: send my verdicts."))


# A push's two runs, as ps shows them: both under launchd, never under their session.
WATCH = (500, 1, "/opt/homebrew/Python.app/Contents/MacOS/Python /p/.claude/tools/push-watch.py a1b2c3d4 10 PANE code")
PROOF = (600, 1, "node code/checks/proof.ts --after-push")


def colour(procs: list, standing: dict = {}, said: str = "Wait: GitHub's checks end, unknown.", github: dict = {}) -> str:
    """A session's colour, its turn ended on `said`, while `procs` run, a proof stands as `standing`, GitHub answered `github`."""
    tab = page.tool("tests-page")
    with mock.patch.object(wake, "table", return_value=procs), \
         mock.patch.object(wake.ports.PROCESSES, "running", return_value=True), \
         mock.patch.object(tab, "pushes", return_value={"10": github} if github else {}), \
         mock.patch.object(wake.registry, "browsers", return_value=[]), \
         mock.patch.object(tab, "standings", return_value=[standing] if standing else []), \
         mock.patch.object(wake.transcripts, "last_said", return_value=("", "", said)):
        return page.live_state(REC, MINE)[1]


class GreenWhileItsPushIsTested(unittest.TestCase):
    """A session read red for ten minutes while GitHub tested its push."""

    # Guards: GitHub's checks on its push, watched for it, read green: a check running,
    # none named yet, another push's end, or GitHub silent; the proof its push started reads green.
    def test_its_watched_checks_or_its_proof_read_working(self):
        self.assertEqual(colour([WATCH]), "green")
        for github in ({"sha": "a1b2c3d4", "said": "", "running": 1, "checks": [{}]},
                       {"sha": "a1b2c3d4", "said": "", "running": 0, "checks": []},
                       {"sha": "e5f6a7b8", "said": "", "running": 0, "checks": [{}]},
                       {"sha": "a1b2c3d4", "said": "GitHub does not answer", "running": 0}):
            self.assertEqual(colour([WATCH], github=github), "green", github)
        self.assertEqual(colour([PROOF], {"pid": 600, "above": [1], "steps": []}), "green")

    # Guards: GitHub's checks ended, its watch yet to hear it, reads red. GitHub's
    # list missed a push, so its watch ran on after a red end. Both over,
    # it waits on me; a standing whose proof died, its pid another program's, reads red;
    # another session's push never greens this one; a move asking me waits on me, its push tested or not.
    def test_ended_dead_anothers_or_an_ask_reads_idle(self):
        ended = {"sha": "a1b2c3d4", "said": "", "running": 0, "red": 3, "checks": [{}]}
        self.assertEqual(colour([WATCH], github=ended), "red")
        self.assertEqual(colour([]), "red")
        self.assertEqual(colour([(600, 1, "node server.ts")], {"pid": 600, "above": [1], "steps": []}), "red")
        other = (500, 1, WATCH[2].replace(" 10 ", " 11 "))
        self.assertEqual(colour([other, PROOF], {"pid": 600, "above": [2], "steps": []}), "red")
        self.assertEqual(colour([WATCH], said="Ruling: keep the plan."), "red")


# A whole run started detached, as ps shows it: under launchd, never under its session.
RUN = (700, 1, "node /copy/code/checks/whole-test-run.ts --to-the-end")


def detached(session: str, exit: str = "", procs: tuple = (RUN,)) -> str:
    """A session's colour while `procs` run and one run's folder names pid 700 and `session`, ended with `exit`."""
    tab = page.tool("tests-page")
    with tempfile.TemporaryDirectory() as logs:
        folder = os.path.join(logs, "2026-12-10-14-08-50")
        os.mkdir(folder)
        for name, words in (("pid", "700"), ("session", session), ("exit", exit)):
            if words:
                with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
                    f.write(words)
        with mock.patch.object(tab, "LOGS", logs):
            return colour(list(procs), said="Wait: the proof ends near 14:30. Then the push.")


class GreenWhileItsDetachedRunRuns(unittest.TestCase):
    """A session read red while its proof ran, started detached."""

    # Guards: a run under no session, its folder naming this session, reads green; ended,
    # its runner gone, or naming another session's process, it greens nobody.
    def test_a_run_naming_its_session_reads_working_until_it_ends(self):
        self.assertEqual(detached("10 1"), "green")
        self.assertEqual(detached("10 1", exit="0"), "red")
        self.assertEqual(detached("10 1", procs=()), "red")
        self.assertEqual(detached("10 999"), "red")


ASKED = {"type": "assistant", "uuid": "a1", "parentUuid": None,
         "message": {"content": [{"type": "text", "text": '**Your move**\n\nRuling: say "push", and I run it.'}]}}
# My push word, as Claude Code records a prompt a hook answered: no user record, one system line.
ANSWERED = {"type": "system", "subtype": "informational", "uuid": "s1", "parentUuid": "a1",
            "content": "UserPromptSubmit operation blocked by hook:\n13 commits saved."}


def move_of(records: list) -> str:
    """The move last_said() reads from a transcript holding `records`."""
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "t.jsonl")
        with open(path, "w", encoding="utf-8") as f:
            f.write("".join(json.dumps(d) + "\n" for d in records))
        return wake.transcripts.last_said(path)[2]


class AnAskIAnsweredThroughAHookNoLongerAsks(unittest.TestCase):
    """A session read red while its push ran: its Ruling stood, though I had typed push."""

    # Guards: an ask stands until I answer; my prompt a hook answered is my turn, so nothing is said since.
    def test_a_prompt_a_hook_answered_ends_the_ask_before_it(self):
        self.assertTrue(wake.ASKS.match(move_of([ASKED])))
        self.assertEqual(move_of([ASKED, ANSWERED]), "")


if __name__ == "__main__":
    unittest.main(verbosity=1)
