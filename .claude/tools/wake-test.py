#!/usr/bin/env python3
"""Check what colours a session once its turn is over: its own work by lib/wake.py, its wait on others by lib/awaited.py, its wait in this Mac's line by lib/in_line.py."""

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
    """A session's colour, as state() reads it."""
    return state(procs, standing, said, github)[1]


# Every session running beside MINE, by number.
OTHERS = {nn: {"number": nn, "session_id": f"s{nn}", "transcript": f"{nn}.jsonl"} for nn in ("16", "97", "99")}


def state(procs: list, standing: dict = {}, said: str = "Wait: GitHub's checks end, unknown.", github: dict = {},
          mine: dict = MINE) -> tuple:
    """A session's (word, colour), its turn ended on `said`, while `procs` run, a proof stands as `standing`, GitHub answered `github`."""
    tab = page.tool("tests-page")
    with mock.patch.object(wake, "table", return_value=procs), \
         mock.patch.object(wake.registry, "entries", return_value={**OTHERS, "10": mine}), \
         mock.patch.object(wake.registry, "claude_records", return_value={f"s{nn}": REC for nn in OTHERS}), \
         mock.patch.object(wake.ports.PROCESSES, "running", return_value=True), \
         mock.patch.object(tab, "pushes", return_value={"10": github} if github else {}), \
         mock.patch.object(wake.registry, "browsers", return_value=[]), \
         mock.patch.object(tab, "standings", return_value=[standing] if standing else []), \
         mock.patch.object(wake.transcripts, "last_said", return_value=("", "", said)):
        return page.live_state(REC, mine)[:2]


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


class ATableOfWhatWaitsOnMeAsksMe(unittest.TestCase):
    """A lead's silent wake ends on one line of news and its table, with no move: it must still read as waiting on me."""

    # Guards: such a turn read as a note, so 1100 showed the lead at work while two acts waited on me.
    def test_a_turn_ending_on_the_table_asks_its_first_row_and_any_other_table_asks_nothing(self):
        def says(text: str) -> list:
            return [ASKED, {**ASKED, "uuid": "a2", "message": {"content": [{"type": "text", "text": text}]}}]
        rows = "| Session 23, its Prototype tab | The Search page | Press Send |\n| Session 21, its chat | A message | Send it |"
        table = f"Session 24's test ended.\n\n| Open | What you see | What you do |\n|---|---|---|\n{rows}"
        move = move_of(says(table))
        self.assertEqual(move, "Action: Session 23, its Prototype tab: Press Send")
        self.assertTrue(wake.asks(move))
        # In a turn with a move, the move stands.
        self.assertEqual(move_of(says(f"{table}\n\n**Your move**\n\nAction: do row 1.")), "Action: do row 1.")
        self.assertFalse(wake.asks(move_of(says(f"Three ran.\n\n| Test | Result | Time |\n|---|---|---|\n{rows}"))))


# The wait hooks/unwatched.py arms, as ps shows it: under its session's Claude process.
ARMED = (800, 1, "python3 .claude/tools/transcript.py wait 99 --rewake")


class AHandOffWaitsOnMeWhateverWaitRuns(unittest.TestCase):
    """A session read green, working, while its move handed me words to send."""

    # Guards: each of talking.md's five hand-offs reads idle, red, an armed wait behind it:
    # the word app-door.py tells as "waits on you".
    def test_a_hand_off_reads_waiting_on_me_an_armed_wait_behind_it(self):
        for said in ("Send to session 97.", "Send to session 97: my approvals message above.",
                     "Send my verdicts on session 02's page.", "Type `/9-stop`.", "Type `/9-stop` in session 20.",
                     "Paste `.claude/state/sessions/70/blurb.md` into ChatGPT."):
            self.assertEqual(state([ARMED], said=said), ("idle", "red"), said)


class AWaitOnAnotherSessionReadsRed(unittest.TestCase):
    """A session read green while only its wait script ran; a finished Codex session read red while another held its work."""

    def waits(self, said: str, procs: list = (), mine: dict = MINE) -> tuple:
        return (*state(list(procs), said=said, mine=mine), page.awaited.of("10"))

    # Guards: a Wait naming a running session awaits it, its wait script running or not; its own test still reads
    # green; a Wait on a session that ended, on nobody, or a wave of its own unsent, waits on me.
    def test_a_wait_on_a_running_session_awaits_it(self):
        said = "Wait: session 99 ends its check."
        self.assertEqual(self.waits(said, [ARMED]), ("awaiting", "red", ["99"]))
        self.assertEqual(self.waits(said), ("awaiting", "red", ["99"]))
        with mock.patch.object(wake, "testing", return_value=True):
            self.assertEqual(self.waits(said, [ARMED]), ("working", "green", []))
        self.assertEqual(self.waits("Wait: session 55 ends its check."), ("idle", "red", []))
        self.assertEqual(self.waits("Wait: the new page lands."), ("idle", "red", []))
        import waves
        with mock.patch.object(waves, "newest", return_value=(3, "", {}, [])):
            self.assertEqual(self.waits(said, [ARMED]), ("idle", "red", []))

    # Guards: another company's AI, its work handed in, awaits the session that launched it; its question waits on me.
    def test_a_finished_outside_ai_awaits_its_launcher(self):
        import ties
        codex = {**MINE, "ai": "codex-1", ties.KEY: {"seat": "16", "session": "s16"}}
        for said, expected in (("Both reports are written.", ("awaiting", "red", ["16"])),
                               ("**Your move**\n\nAction: compare both looks.", ("idle", "red", []))):
            with mock.patch.object(wake.transcripts, "last_kept", return_value=[("", "", [said], "")]):
                self.assertEqual(self.waits("", mine=codex), expected)

    # Guards: a command waiting on sessions names them; one on its own helpers, or any other, is no such wait.
    def test_a_command_names_the_sessions_it_waits_on(self):
        on = wake.transcripts.waits_on
        self.assertEqual(on("python3 .claude/tools/transcript.py wait 05 11 --since 2026-12-18T12:51:00"), ["05", "11"])
        self.assertEqual(on("cd /p && python3 .claude/tools/outside-ai.py wait 15"), ["15"])
        self.assertEqual(on("python3 .claude/tools/transcript.py wait --awake"), [])
        self.assertIsNone(on("python3 .claude/tools/transcript.py wait a.md b.md --all"))
        self.assertIsNone(on("pnpm test"))

    # Guards: a turn ending on a wait is heard as on me, and that wait turning to me; nothing on it working again.
    # A run waiting its turn ended no turn: joining the line is not heard, and its end is.
    def test_a_turn_ending_on_a_wait_is_acted_on(self):
        works, mine, waits, line = ("green", "working"), ("red", "idle"), ("red", "awaiting"), ("green", "queued")
        for was, now, heard in ((works, mine, 1), (works, waits, 1), (waits, mine, 1), (waits, works, 0),
                                (mine, waits, 0), (works, line, 0), (line, works, 0), (line, mine, 1),
                                (line, waits, 1)):
            acts = []
            with mock.patch.object(page, "colours", return_value={"10": (*now, "")}):
                page.acted({"10": (*was, "")}, [lambda *a: acts.append(a)])
            self.assertEqual(len(acts), heard, (was, now))


# The made-up AI is process 40. One command of its own runs under Claude in its shell, under Codex bare.
SHELL = (41, 40, "/bin/bash -c source /x/shell-snapshots/snapshot-bash-a.sh && eval 'pnpm test'")
CHECK = (41, 40, "/opt/homebrew/bin/python3 .claude/tools/prototype.py check 10 agenda")
# Its run's place in the line, and that run once its turn came.
DOOR = (42, 41, "node code/checks/heavy-turn.ts a hidden browser")
LIMIT = (42, 41, "node ../../checks/test-limit.ts node --test a.test.ts")
TURN = (43, 42, "node --test a.test.ts")


class AWaitInThisMacsLineReadsGreen(unittest.TestCase):
    """A session's own run waiting behind other sessions' runs is told apart from one in its turn, by its word."""

    def read(self, procs: list, places: list, status: str = "busy", asked: tuple = ("Bash",), said: str = "", **mine) -> tuple:
        """The made-up AI's (word, colour), and what it waits its turn for, its last calls ASKED unanswered."""
        tab = page.tool("tests-page")
        with tempfile.TemporaryDirectory() as tmp:
            os.mkdir(os.path.join(tmp, "queue"))
            for place in places:
                open(os.path.join(tmp, "queue", place), "w").close()
            talk = os.path.join(tmp, "t.jsonl")
            with open(talk, "w", encoding="utf-8") as f:
                f.write(json.dumps({"type": "assistant", "message": {"content": [
                    {"type": "tool_use", "id": f"c{i}", "name": name, "input": {}} for i, name in enumerate(asked)]}}) + "\n")
            mine = {**MINE, "transcript": talk, **mine}
            rec = {"pid": 40, "status": status}
            with mock.patch.object(tab, "LIMIT_LOG", os.path.join(tmp, "log")), \
                 mock.patch.object(tab, "LOGS", os.path.join(tmp, "runs")), \
                 mock.patch.object(wake, "table", return_value=[(40, 1, "claude"), (50, 1, "node other.ts"), *procs]), \
                 mock.patch.object(wake.registry, "entries", return_value={"10": mine}), \
                 mock.patch.object(wake.registry, "claude_records", return_value={}), \
                 mock.patch.object(wake.registry, "browsers", return_value=[]), \
                 mock.patch.object(tab, "standings", return_value=[]), \
                 mock.patch.object(wake.transcripts, "of", return_value=talk), \
                 mock.patch.object(wake.transcripts, "last_said", return_value=("", "", said)):
                got = page.live_state(rec, mine)[:2]
                return (*got, {k: v for k, v in page.in_line.of("10").items() if k != "tops"})

    # Guards: a command only waiting its turn reads queued, whatever AI runs it, and working once its turn starts.
    def test_a_codex_and_a_claude_session_read_green_in_the_line_and_in_their_turn(self):
        ahead = ["1797620000000-50", "1797620001000-50"]
        for what, own, ai in (("Claude", [SHELL, LIMIT], {}), ("Codex", [CHECK, DOOR], {"ai": "codex-1"})):
            waits = self.read(own, [*ahead, "1797620002000-42"], **ai)
            self.assertEqual(waits, ("queued", "green", {"before": 2, "at": 1797620002}), what)
            turn = self.read([*own, TURN], ahead, **ai)
            self.assertEqual(turn, ("working", "green", {}), what)
            print(f"{what}: in the line {waits}, in its turn {turn}")
        # Its turn over, its test still waiting behind a push's proof and a team's run, which go first.
        self.assertEqual(self.read([SHELL, LIMIT], ["1797620002000-42", "0-1797620009000-50", "1-1797620009000-50"],
                                   "shell", ()), ("queued", "green", {"before": 2, "at": 1797620002}))

    # Guards: a session working beside its wait, one whose move waits on me, or a place its run left.
    def test_a_session_doing_anything_else_keeps_its_colour(self):
        place = ["1797620002000-42"]
        other = (44, 40, SHELL[2].replace("pnpm test", "node build.ts"))
        beside = (45, 41, "node --test b.test.ts")
        for why, got in {
                "it thinks": self.read([SHELL, LIMIT], place, asked=()),
                "it reads a file too": self.read([SHELL, LIMIT], place, asked=("Bash", "Read")),
                "another command of its runs": self.read([SHELL, LIMIT, other], place),
                "another test of its runs": self.read([SHELL, LIMIT, beside], place),
                "its run left the line": self.read([SHELL, LIMIT], ["1797620002000-77"])}.items():
            self.assertEqual(got, ("working", "green", {}), why)
        self.assertEqual(self.read([SHELL, LIMIT], place, "shell", (), said="Ruling: keep the plan."), ("idle", "red", {}))


if __name__ == "__main__":
    unittest.main(verbosity=1)
