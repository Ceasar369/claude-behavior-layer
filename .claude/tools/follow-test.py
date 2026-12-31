#!/usr/bin/env python3
"""Checks follows, drives and their one wait, on seats in a folder of their own."""

import importlib.util
import io
import json
import os
import sys
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import drive  # noqa: E402
import finish  # noqa: E402
import follow  # noqa: E402
import hear  # noqa: E402
import launch  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402
import ties  # noqa: E402
import transcripts  # noqa: E402
import typist  # noqa: E402

# The reader itself, which Seats puts made-up turns in place of.
READ_TURNS = transcripts.turns


def tool(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


wait_tool = tool("transcript_tool_test", os.path.join(HERE, "transcript.py"))
follow_tool = tool("follow_tool_test", os.path.join(HERE, "follow.py"))
unwatched = tool("unwatched_test", os.path.join(os.path.dirname(HERE), "hooks", "unwatched.py"))
successor_tool = tool("successor_tool_test", os.path.join(HERE, "successor.py"))
stop_hook = tool("stop_hook_test", os.path.join(os.path.dirname(HERE), "hooks", "9-stop.py"))

SID = {"01": "aaaaaaaa-0000-0000-0000-000000000001", "10": "aaaaaaaa-0000-0000-0000-000000000010",
       "11": "aaaaaaaa-0000-0000-0000-000000000011", "12": "aaaaaaaa-0000-0000-0000-000000000012"}
NEW = "bbbbbbbb-0000-0000-0000-000000000010"
TURNS = [("User", "17:00", ["go"], "2026-10-29T17:00:00"),
         ("Session 10", "17:01", ["asked"], "2026-10-29T17:01:00"),
         ("User", "17:02", ["yes"], "2026-10-29T17:02:00"),
         ("Session 10", "17:03", ["done it"], "2026-10-29T17:03:00")]


class Seats(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.held = {n: {"number": n, "title": f"{n}-test", "session_id": SID[n],
                         "transcript": os.path.join(self.work.name, f"{SID[n]}.jsonl"), "claimed": "2026-10-29T16:00:00"}
                     for n in SID}
        for n, rec in self.held.items():
            os.makedirs(os.path.join(self.work.name, n), exist_ok=True)
            with open(rec["transcript"], "w") as f:
                f.write("{}\n")
        for p in (patch.object(registry, "WORK", self.work.name),
                  patch.object(registry, "entries", side_effect=lambda: self.held),
                  patch.object(registry, "claude_records", return_value={}),
                  patch.object(transcripts, "turns", return_value=TURNS),
                  patch.object(drive, "state", return_value="")):
            p.start()
            self.addCleanup(p.stop)
        for n, rec in self.held.items():
            with open(os.path.join(registry.folder(n), registry.RECORD), "w") as f:
                json.dump(rec, f)

    def wave(self, nn, k):
        os.makedirs(os.path.join(registry.folder(nn), registry.WAVES), exist_ok=True)
        with open(os.path.join(registry.folder(nn), registry.WAVES, f"wave-{k}.md"), "w") as f:
            f.write("sent:\n\n## 1 · An item\n")

    def claim(self, nn, sid):
        """Another session claims NN: its record, written as a claim writes it."""
        self.held[nn] = {**self.held[nn], "session_id": sid}
        with open(os.path.join(registry.folder(nn), registry.RECORD), "w") as f:
            json.dump(self.held[nn], f)


def fresh(test: unittest.TestCase) -> None:
    """A new folder of seats for TEST, as its setUp builds it."""
    test.doCleanups()
    test.setUp()


class DriveTest(Seats):
    # Guards: a seat stopped to ask me to quote words before it could only watch; a driver typing into,
    # or closing, another session that took a driven one's number; a resume line typed into a drive I paused.
    def test_a_seat_follows_with_no_words_of_mine_and_only_the_same_session(self):
        """A follow takes no words of mine; it still refuses itself, a free number and a session it drives."""
        self.assertEqual(follow_tool.refused("01", "12", ""), "")
        self.assertIn("it is this seat", follow_tool.refused("01", "01", ""))
        successor.take("01", ["11"], "t")
        self.assertIn("you drive it", follow_tool.refused("01", "11", ""))
        # A paused drive is never typed into.
        fresh(self)
        follow.take("01", "10", "a", "b")
        with patch.object(drive, "state", return_value="paused"), patch.object(registry, "tail", return_value=[]):
            self.assertEqual(finish.driving(), {})
        # A reused number is never shown driven.
        fresh(self)
        successor.take("01", ["11"], "t")
        self.assertEqual(successor.drivers(), {"11": "01"})
        self.claim("11", NEW)
        self.assertEqual(successor.drivers(), {})
        # Nor followed: another session on 10 is another one, even with the same title.
        follow.take("01", "10", "a", "b")
        self.claim("10", NEW)
        self.assertEqual(follow.following("01"), {})


class WaitTest(Seats):
    def run_wait(self, kinds, move=""):
        """The one wait, its finishes read off `kinds`, every hear answered at once."""
        def read(n, mark=""):
            k = kinds.get(n, "working")
            return finish.found(k, "2026-10-29T17:10:00" if k in ("asking", "done", "waits") else None, move=move)
        out = io.StringIO()
        with patch.object(finish, "read", side_effect=read), \
                patch.object(hear, "until", side_effect=lambda check, *a, **k: check()), \
                patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": SID["01"]}), redirect_stdout(out):
            wait_tool.seat_main("01", SID["01"], 0)
        return out.getvalue()

    # Guards: Wave 13, item 41, S15: a waves follow stayed silent on a Ruling asked in chat, with no wave.
    def test_a_waves_follow_wakes_on_a_move_asking_me_and_only_on_one(self):
        for move in ("Ruling: keep the plan.", "Action: press Launch on 1100.", "Answer: which account?"):
            with self.subTest(move):
                follow.take("01", "10", "its waves", "it stops", on_waves=True)
                # Each move is new: what the run before read is dropped.
                follow.update("01", follow.path("01"), lambda d: (d["10"].pop("read", None), d["10"].update(
                    {"bookmark": "2026-10-29T17:05:00", "wave": 0})))
                said = self.run_wait({"10": "asking"}, move=move)
                self.assertTrue(said.startswith("Woke on 10."), said)
                self.assertIn(f"10 · asking · {move}", said)
        # A move asking me nothing stays quiet.
        fresh(self)
        follow.take("01", "10", "its waves", "it stops", on_waves=True)
        follow.update("01", follow.path("01"), lambda d: d["10"].update({"bookmark": "2026-10-29T17:05:00"}))
        said = self.run_wait({"10": "asking"}, move="Nothing waits on you; I go on with B2.")
        self.assertTrue(said.startswith("Woke at its limit"), said)

    def spoke(self, nn, *records):
        """Seat NN's transcript: each (kind, words, seconds past 17:00:00 UTC) as Claude Code writes it. "end" closes a turn."""
        with open(self.held[nn]["transcript"], "w") as f:
            for i, (kind, words, at) in enumerate(records):
                d = {"uuid": f"u{i}", "parentUuid": f"u{i - 1}" if i else None,
                     "timestamp": f"2026-10-29T17:{at // 60:02d}:{at % 60:02d}.000Z"}
                d.update({"type": "system", "subtype": "turn_duration"} if kind == "end" else
                         {"type": kind, "message": {"role": kind, "content": [{"type": "text", "text": words}]}})
                f.write(json.dumps(d) + "\n")
        registry.TAILS.pop(self.held[nn]["transcript"], None)

    def here(self, at):
        """A spoke() moment, as a bookmark on this Mac's clock."""
        return transcripts.stamp({"timestamp": f"2026-10-29T17:{at // 60:02d}:{at % 60:02d}.000Z"})

    def waited(self, mark, kind="waits", at=600, move="Wait: team 30 builds."):
        """Seat 01's one wait, its waves follow of 10 bookmarked at `mark`, 10's finish read as given."""
        follow.take("01", "10", "its waves", "it stops", on_waves=True)
        follow.update("01", follow.path("01"), lambda d: (d["10"].pop("read", None), d["10"].update(
            {"bookmark": self.here(mark), "wave": 0})))
        out = io.StringIO()
        found = finish.found(kind, None if kind == "working" else self.here(at), move="" if kind == "working" else move)
        with patch.object(finish, "read", side_effect=lambda n, mark="": found if n == "10" else finish.found("working")), \
                patch.object(hear, "until", side_effect=lambda check, *a, **k: check()), \
                patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": SID["01"]}), redirect_stdout(out):
            wait_tool.seat_main("01", SID["01"], 0)
        return out.getvalue()

    # Guards: a session reading red for minutes after I had done what its Action asked; then one woken five
    # times in four minutes by turns I had typed nothing for, only to repeat its Action.
    def test_my_typing_where_my_advisors_action_sent_me_wakes_it_and_a_bare_turn_does_not(self):
        self.spoke("01", ("user", "Advise me.", 0), ("assistant", "**Your move**\n\nAction: send that hold to session 10.", 300),
                   ("end", "", 301))
        hold, before = "Launch nothing more.", ("user", "Build it.", 100)
        ended = (("assistant", "**Your move**\n\nWait: team 30 builds.", 600), ("end", "", 600))
        reads = patch.object(transcripts, "turns", READ_TURNS)
        reads.start()
        self.addCleanup(reads.stop)
        self.spoke("10", before, ("user", hold, 400), *ended)
        said = self.waited(240)
        self.assertTrue(said.startswith("Woke on 10."), said)
        self.assertIn("Your Action named it", said)
        print("woke: I typed into session 10 after the Action")
        # The same line typed there by another session, or by my advisor itself, is none of mine.
        for by in ("12", "01"):
            with self.subTest(typed_by=by), patch.object(typist, "into", side_effect=lambda nn: [
                    {"at": self.here(399), "by": by, "line": typist.digest(hold)}]), patch.object(
                    successor, "typed_by", return_value={successor.plain(hold)} if by == "01" else set()):
                self.assertTrue(self.waited(240).startswith("Woke at its limit"))
        self.spoke("10", before, *ended)
        # A question for me wakes it, typed or not.
        said = self.waited(240, "asking", move="Ruling: I launch stage 2.")
        self.assertTrue(said.startswith("Woke on 10."), said)
        with self.subTest("nothing typed"):
            said = self.waited(240)
            self.assertTrue(said.startswith("Woke at its limit"), said)
            print("slept: session 10 ended a turn, and I had typed nothing there")
        self.spoke("10", before, ("user", hold, 400), *ended)
        # Quiet unless my advisor's Action names that session, and came first.
        for move, at in (("Wait: session 10 speaks next.", 300), ("Action: press Launch on 1100.", 300),
                         ("Ruling: I ready a fresh writer for seat 10.", 300), ("Action: send that yes to session 11.", 300),
                         ("Action: send that yes to session 10.", 700)):
            with self.subTest(move, at=at):
                self.spoke("01", ("user", "Advise me.", 0), ("assistant", f"**Your move**\n\n{move}", at), ("end", "", at + 1))
                said = self.waited(240)
                self.assertTrue(said.startswith("Woke at its limit"), said)

    # Guards: an advisor that typed my ask into a session, then waited on its document, slept through its finish.
    def test_a_turn_ending_on_work_its_advisor_waits_on_wakes_it(self):
        finished = "Wait: you read the document; I stay idle meanwhile."
        asked = "Write me one explanation document."
        self.spoke("10", ("user", asked, 250), ("assistant", f"**Your move**\n\n{finished}", 600), ("end", "", 600))
        waiting = "Wait: session 10 finishes the document. I'll tell you when."
        self.spoke("01", ("user", "Ask it.", 0), ("assistant", f"**Your move**\n\n{waiting}", 300), ("end", "", 301))
        said = self.waited(240, move=finished)
        self.assertTrue(said.startswith("Woke on 10."), said)
        self.assertIn("You wait on its work", said)
        # Typing into it wakes the same, whatever the advisor's move.
        self.spoke("01", ("user", "Ask it.", 0), ("assistant", "**Your move**\n\nWait: my agent reads it.", 300),
                   ("end", "", 301))
        with patch.object(successor, "typed_by", return_value={successor.plain(asked)}):
            self.assertTrue(self.waited(240, move=finished).startswith("Woke on 10."))
            # Its own run or agent still working is no finish: it waits, its bookmark kept.
            with patch("wake.waiting", return_value=True):
                self.assertTrue(self.waited(240, move=finished).startswith("Woke at its limit"))
            self.assertEqual(follow.records(follow.path("01"))["10"]["bookmark"], self.here(240))
        # A standing Wait on its next ask, or a Wait older than its finish's turn, stays quiet.
        for move, at in (("Wait: session 10 next waits on you.", 300), (waiting, 700)):
            with self.subTest(move, at=at):
                self.spoke("01", ("user", "Ask it.", 0), ("assistant", f"**Your move**\n\n{move}", at), ("end", "", at + 1))
                self.assertTrue(self.waited(240, move=finished).startswith("Woke at its limit"))

    # Guards: a Ruling overtaken by a message, never reaching its advisor.
    def test_an_ask_overtaken_by_the_next_turn_wakes_its_follower(self):
        asked = (("user", "go", 100), ("assistant", "**Your move**\n\nRuling: I reword thirteen openings.", 200), ("end", "", 200),
                 ("user", "Session 03, my driver, reports.", 201))
        for kind, more in (("working", (("assistant", "Looking.", 210),)),
                           ("waits", (("assistant", "**Your move**\n\nWait: team 30 builds.", 600), ("end", "", 600)))):
            with self.subTest(kind):
                self.spoke("10", *asked, *more)
                said = self.waited(150, kind)
                self.assertTrue(said.startswith("Woke on 10."), said)
                self.assertIn("10 · asking · Ruling: I reword thirteen openings.", said)
                self.assertIn("another turn overtook", said)
                # It was read: the same ask never wakes it twice.
                follow.armed("01", follow.path("01"), SID["01"])
                self.assertEqual(follow.records(follow.path("01"))["10"]["bookmark"], self.here(200))
        # An ask already read never wakes again.
        self.spoke("10", ("user", "go", 100), ("assistant", "**Your move**\n\nRuling: I reword thirteen openings.", 200),
                   ("end", "", 200), ("user", "Yes.", 201), ("assistant", "**Your move**\n\nWait: team 30 builds.", 600),
                   ("end", "", 600))
        self.assertTrue(self.waited(200).startswith("Woke at its limit"))

    # Guards: a peers session finished on a Wait naming its advisor, and the advisor slept until I typed.
    def test_a_finish_naming_its_follower_wakes_it(self):
        handed = "Wait: session 01 judges wave 2, then you rule it."
        said = self.waited(240, move=handed)
        self.assertTrue(said.startswith("Woke on 10."), said)
        self.assertIn("Its finish names you", said)
        # Its next turn, already running, never hides it.
        self.spoke("10", ("user", "go", 100), ("assistant", f"**Your move**\n\n{handed}", 200), ("end", "", 200),
                   ("user", "An agent finished.", 201), ("assistant", "Looking.", 210))
        said = self.waited(150, "working")
        self.assertTrue(said.startswith("Woke on 10."), said)
        self.assertIn(f"10 · waits · {handed}", said)
        # One naming another session stays quiet.
        fresh(self)
        self.assertTrue(self.waited(240, move="Wait: session 11 judges wave 2.").startswith("Woke at its limit"))

    # Guards: a driver woken again on an ask it already read, and typed no answer to.
    def test_a_repeated_ask_wakes_its_driver_only_on_something_new(self):
        """A repeated ask the driver already read wakes it only on something new."""
        successor.take("01", ["11"], "")
        said = self.run_wait({"11": "asking"}, move="Answer: rule items 12 to 15, still on your page.")
        self.assertTrue(said.startswith("Woke on 11."), said)
        follow.armed("01", successor.path("01"), SID["01"])
        self.assertEqual(successor.taken("01")["11"]["move"], "answer: rule items 12 to 15, still on your page.")
        follow.update("01", successor.path("01"), lambda d: d["11"].update({"bookmark": "2026-10-29T17:05:00"}))
        said = self.run_wait({"11": "asking"}, move="Answer:  rule items 12 to 15, still on your page.")
        self.assertTrue(said.startswith("Woke at its limit"), said)
        self.assertEqual(successor.taken("01")["11"]["bookmark"], "2026-10-29T17:10:00")
        with open(os.path.join(registry.folder("01"), "wakes.log")) as f:
            self.assertIn("quiet · 11 asking at 2026-10-29T17:10:00, its ask repeated, nothing closed or reported",
                          f.read())
        follow.update("01", successor.path("01"), lambda d: d["11"].update({"bookmark": "2026-10-29T17:05:00"}))
        self.assertTrue(self.run_wait({"11": "asking"}, move="Ruling: item 13 stands.").startswith("Woke on 11."))
        # Guards: a session asking to close a seat again, for another mission, word for word,
        # and its driver never waking.
        fresh(self)
        move = "Ruling: I close session 12; its watcher note is handled."
        successor.take("11", ["12"], "")
        self.read_once("asking", move)
        # The same ask, the same session on 12: nothing new.
        self.assertTrue(self.run_wait({"11": "asking"}, move=move).startswith("Woke at its limit"))
        # The seat closed 12, and launched its next mission on that number.
        successor.release("11", ["12"])
        self.claim("12", NEW)
        successor.take("11", ["12"], "")
        follow.update("01", successor.path("01"), lambda d: d["11"].update({"bookmark": "2026-10-29T17:05:00"}))
        self.assertTrue(self.run_wait({"11": "asking"}, move=move).startswith("Woke on 11."))
        # Guards: a session asking again, word for word, after its driver's typed answer, and waking nobody for good.
        fresh(self)
        move = "Ruling: I delete the stale lines."
        self.read_once("asking", move)
        self.assertTrue(self.run_wait({"11": "asking"}, move=move).startswith("Woke at its limit"))
        # Driver 01 types its yes into 11, which takes it, acts, and asks the same words again.
        with open(self.held["01"]["transcript"], "w") as f:
            f.write(json.dumps({"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Bash", "input": {
                "command": "python3 .claude/tools/panes.py say --to 11 --line 'Yes.  Delete them.'"}}]}}) + "\n")
        turns = TURNS + [("User", "17:12", ["Yes. Delete them."], "2026-10-29T17:12:00"),
                         ("Session 11", "17:13", ["asked again"], "2026-10-29T17:13:00")]
        follow.update("01", successor.path("01"), lambda d: d["11"].update({"bookmark": "2026-10-29T17:05:00"}))
        with patch.object(transcripts, "turns", return_value=turns):
            self.assertTrue(self.run_wait({"11": "asking"}, move=move).startswith("Woke on 11."))
        # Guards: a session closing its wave while its driver's move was already read, and the driver never waking.
        fresh(self)
        move = "Action: tell session 70 D1 is complete. Its report: `.claude/state/sessions/71/report.md`."
        self.wave("11", 1)
        self.read_once("asking", move)
        with open(os.path.join(registry.folder("11"), registry.WAVES, "wave-1.md"), "w") as f:
            f.write("sent: 2026-10-29T17:06:00\nclosed: 2026-10-29T17:09:00\n\n## 1 · An item\n")
        self.assertTrue(self.run_wait({"11": "asking"}, move=move).startswith("Woke on 11."))
        # Guards: a lead ending six turns on one same Wait, its missions closing beside it, each waking its driver.
        for kind, move in (("waits", "Wait: session 01 checks the next mission."),("done", "Wait for session 01's review.")):
            fresh(self)
            self.read_once(kind, move)
            if kind == "waits":
                successor.take("11", ["12"], "")
            self.assertTrue(self.run_wait({"11": kind}, move=move).startswith("Woke at its limit"), kind)
            follow.update("01", successor.path("01"), lambda d: d["11"].update({"bookmark": "2026-10-29T17:05:00"}))
            self.assertTrue(self.run_wait({"11": kind}, move="Wait: session 01 reads my new file.").startswith("Woke on 11."))
            # Its report written since is new work.
            fresh(self)
            self.read_once(kind, move)
            with open(os.path.join(registry.folder("11"), follow.REPORT), "w") as f:
                f.write("# Done\n")
            self.assertTrue(self.run_wait({"11": kind}, move=move).startswith("Woke on 11."), kind)
        # Guards: one wave left open waking its driver at the end of each of its turns.
        fresh(self)
        self.wave("11", 1)
        successor.take("01", ["11"], "")
        self.assertTrue(self.run_wait({"11": "idle"}).startswith("Woke on 11."))
        self.assertTrue(self.run_wait({"11": "idle"}).startswith("Woke at its limit"))
        self.wave("11", 2)
        self.assertTrue(self.run_wait({"11": "idle"}).startswith("Woke on 11."))

    # Guards: the wait's own idle wake, at 15 and 60 minutes, a second watcher of silence beside the stall alarm.
    def test_a_session_idle_90_minutes_never_wakes_the_wait(self):
        successor.take("01", ["11"], "")
        long_ago = time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - 90 * 60))
        follow.update("01", successor.path("01"), lambda d: d["11"].update({"bookmark": long_ago}))
        said = self.run_wait({"11": "idle"})
        self.assertTrue(said.startswith("Woke at its limit"), said)
        self.assertNotIn("idle", said.splitlines()[0])
        self.assertFalse(hasattr(wait_tool, "idle_at"))

    def read_once(self, kind, move):
        """Driver 01 woke on 11's finish and armed again: its move and work are read."""
        successor.take("01", ["11"], "")
        self.assertTrue(self.run_wait({"11": kind}, move=move).startswith("Woke on 11."))
        follow.armed("01", successor.path("01"), SID["01"])
        follow.update("01", successor.path("01"), lambda d: d["11"].update({"bookmark": "2026-10-29T17:05:00"}))


class DrivenFinishTest(Seats):
    """A driven session's real transcript, read by the real finish."""

    def finished(self, move: str, asked: int = 60, ended: bool = False, wakes: bool = True,
                 label: str = "**Your move**\n") -> str:
        """A driven seat answers my words, typed ASKED seconds ago, its turn over on MOVE, its run `ended` since; then the wait runs."""
        # Its run ended, the session reads idle a moment, then busy once its next turn opens, unless it never `wakes`.
        logged = os.path.join(registry.folder("01"), "wakes.log")
        status = lambda: "busy" if ended and wakes and os.path.isfile(logged) and "quiet" in open(logged).read() else "idle"
        utc = lambda s: time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() - s))
        # Claude Code's records as a run's end left them in a real transcript: its notice queued, then opening a turn.
        notice = ("<task-notification>\n<task-id>b2gqopbkh</task-id>\n<status>completed</status>\n"
                  "<summary>Background command \"Prove the check\" completed (exit code 0)</summary>\n</task-notification>")
        run = ({"type": "queue-operation", "operation": "enqueue", "timestamp": utc(20), "content": notice},
               {"type": "queue-operation", "operation": "dequeue", "timestamp": utc(20)},
               {"type": "user", "uuid": "u2", "parentUuid": "s1", "timestamp": utc(20), "turnOrigin": "task_notification",
                "origin": {"kind": "task-notification"}, "message": {"role": "user", "content": notice}})
        with open(self.held["11"]["transcript"], "w") as f:
            for d in ({"type": "user", "uuid": "u1", "parentUuid": None, "timestamp": utc(asked),
                       "message": {"role": "user", "content": "Run /session-report as the mission says, then wait."}},
                      {"type": "assistant", "uuid": "a1", "parentUuid": "u1", "timestamp": utc(30),
                       "message": {"role": "assistant", "content": [
                           {"type": "text", "text": f"The report is written.\n\n{label}{move}"}]}},
                      {"type": "system", "subtype": "turn_duration", "uuid": "s1", "parentUuid": "a1",
                       "timestamp": utc(30)}) + (run if ended else ()):
                f.write(json.dumps(d) + "\n")
        registry.TAILS.pop(self.held["11"]["transcript"], None)
        successor.take("01", ["11"])
        follow.update("01", successor.path("01"), lambda d: d["11"].update(
            {"bookmark": time.strftime(wait_tool.STAMP, time.localtime(time.time() - 45))}))
        out = io.StringIO()
        live = lambda: {SID["11"]: {"status": status(), "pid": 999999, "startedAt": 0}}
        with patch.object(registry, "claude_records", side_effect=live), \
                patch.object(hear, "until", side_effect=lambda check, *a, **k: check()), \
                patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": SID["01"]}), redirect_stdout(out):
            wait_tool.seat_main("01", SID["01"], 0)
        return out.getvalue()

    # Guards: a finished session read as working forever, and its driver never waking.
    def test_a_driven_finish_wakes_its_driver_when_it_needs_it_and_never_for_nothing(self):
        # These words once read working forever.
        said = self.finished("Wait: nothing is running. Session 11 is finished. "
                             "Stop it with `/9-stop` when you are done.")
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn("State: done", said)
        # Guards: a session read as idle and its driver never waking.
        fresh(self)
        said = self.finished("Wait: session 01, your team lead, checks D4 next. "
                             "Then it brings you both unhomed requests.")
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn("State: waits", said)
        follow.armed("01", successor.path("01"), SID["01"])
        self.assertEqual(successor.taken("01")["11"]["move"],
                         "wait: session 01, your team lead, checks d4 next. then it brings you both unhomed requests.")
        # Guards: a wait on its own missions waking its driver for nothing it had to do.
        fresh(self)
        with patch.object(finish.wake, "waiting", return_value=True):
            said = self.finished("Wait: sessions 42 and 43 work. I answer each as their lead.")
        self.assertTrue(said.startswith("Woke at its limit"), said)
        with open(os.path.join(registry.folder("01"), "wakes.log")) as f:
            self.assertIn("quiet · 11 waits", f.read())
        # Guards: "your" naming its driver, which never woke; the two then waited on each other.
        fresh(self)
        said = self.finished("Wait: your last step on the kept set comes next.")
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn("State: waits", said)
        # Guards: a wait on its own command still running woke its driver for nothing.
        fresh(self)
        with patch.object(follow, "working", return_value=True), patch.object(finish.wake, "waiting", return_value=True):
            said = self.finished("Wait: its proof runs, near 16:09.")
        self.assertTrue(said.startswith("Woke at its limit"), said)
        # Guards: a seat finishing the mend its lead typed, its own push watch still running, ending on
        # "Wait: you push." and its lead sitting idle.
        fresh(self)
        typed = {"Run /session-report as the mission says, then wait."}
        with patch.object(follow, "working", return_value=True), \
                patch.object(successor, "typed_by", return_value=typed):
            # Typed before its bookmark, the word was read already: quiet, as before.
            with patch.object(finish.wake, "waiting", return_value=True):
                said = self.finished("Wait: you push. Then I read both verdicts.")
            self.assertTrue(said.startswith("Woke at its limit"), said)
            # Typed since its bookmark, its result wakes the one who typed it.
            said = self.finished("Wait: you push. Then I read both verdicts.", asked=40)
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn("State: waits", said)

    # Guards: a Wait on its own run woke its driver the moment that run ended, its session waking itself next.
    def test_a_wait_on_its_own_run_wakes_nobody_once_it_ends_and_every_other_finish_still_does(self):
        own = "Wait: my proof run finishes on its own. Then I land the fix."
        said = self.finished(own, ended=True)
        self.assertTrue(said.startswith("Woke at its limit"), said)
        with open(os.path.join(registry.folder("01"), "wakes.log")) as f:
            self.assertIn("quiet · 11 waits", f.read())
        # Its run ended too, each of these still wakes the driver.
        for move in ("Wait: session 01 reads my proof next.", "Wait: you push. Then I read both verdicts.",
                     "Ruling: I land the fix now.", "Ruling: I stop this session with `/9-stop`."):
            fresh(self)
            said = self.finished(move, ended=True)
            self.assertTrue(said.startswith("Woke on 11."), (move, said))
        fresh(self)
        with open(os.path.join(registry.folder("11"), follow.REPORT), "w") as f:
            f.write("Done.\n")
        self.assertTrue(self.finished(own, ended=True).startswith("Woke on 11."))
        fresh(self)
        # Its driver's own typing opened that turn: it still waits on its run, never on its driver.
        with patch.object(successor, "typed_by", return_value={"Run /session-report as the mission says, then wait."}):
            self.assertTrue(self.finished(own, asked=40, ended=True).startswith("Woke at its limit"))
        for kind in ("error", "stopped"):
            fresh(self)
            at = time.strftime(wait_tool.STAMP)
            with patch.object(finish, "read", return_value=finish.found(kind, None if kind == "stopped" else at)):
                said = self.finished(own, ended=True)
            self.assertTrue(said.startswith("Woke on 11."), (kind, said))
        # Its run ended but the session never woke: its driver is told nothing can wake its wait.
        fresh(self)
        with patch.object(wait_tool, "SETTLE", 0):
            said = self.finished(own, ended=True, wakes=False)
        self.assertTrue(said.startswith("Nothing can wake this wait."), said)

    # Bug: 57 of 88 wakes ended on almost no words: a note on the way read as a question, and a Wait on its own run.
    def test_a_note_and_a_wait_on_its_own_run_wake_nobody_and_a_question_still_does(self):
        quiet, woke, move_label = "Woke at its limit", "Woke on 11.", "**Your move**\n"
        for label, move, heard in (
                ("", "Still waiting on my two iPhone walks.", quiet),
                ("", "All 121 of my last tests pass on the finished code.", quiet),
                ("", "I told session 01 my tests pass.", quiet),
                ("", "May I delete the old build copy?", woke),
                ("", "May I delete the old build copy?\n\nI hold until you say.", woke),
                ("", "Still waiting on session 01.", woke),
                ("", "Ruling: I delete the old build copy.", woke),
                (move_label, "Rule items 3 and 4 on my page.", woke),
                (move_label, "Wait: the prototype command finishes, then I report which sessions draw.", quiet),
                (move_label, "Wait: my driver reads my two pictures.", woke),
                (move_label, "Wait: session 01, my driver, closes me.", woke),
                (move_label, "Action: type `/9-stop`.", woke)):
            with self.subTest(move=move, label=label):
                fresh(self)
                said = self.finished(move, label=label, ended="command finishes" in move)
                self.assertTrue(said.startswith(heard), said)
        # Named only after its own run, its driver moves later: that run wakes the session itself first.
        page = "Wait: my test run wakes me, then I make the fix. Meanwhile session 01 holds the page."
        code = "Wait: my two runs end, then session 01 says when the code is in."
        for later, runs, heard in ((page, True, quiet), (code, True, quiet), (page, False, woke), (code, False, woke)):
            with self.subTest(later, runs=runs), patch.object(finish.wake, "waiting", return_value=runs):
                fresh(self)
                said = self.finished(later)
                self.assertTrue(said.startswith(heard), said)
        # A report written beside a note is finished work.
        fresh(self)
        with open(os.path.join(registry.folder("11"), follow.REPORT), "w") as f:
            f.write("Done.\n")
        self.assertTrue(self.finished("All my tests pass.", label="").startswith(woke))

    # Bug: 24 of a driver's 34 wakes were none of its own: an ask I answer on its session's page, a Wait on another
    # session, a session I closed myself.
    def test_a_driver_wakes_only_on_what_is_its_own(self):
        def tied(with_me=True, **kept):
            fresh(self)
            self.held["11"].update(ties.tie("01", self.held, with_me))
            if kept:
                successor.take("01", ["11"])
                follow.update("01", successor.path("01"), lambda d: d["11"].update(kept))
        quiet, woke = "Woke at its limit", "Woke on 11."
        ask = "Ruling: agree items 1 to 4 on session 11's page."
        # A session it launched to work with me: its ask is mine, and so is one opening on "you".
        for move, heard in ((ask, quiet), ("Wait: you rule both looks first.", quiet),
                            ("Wait: session 34's report, then I judge it.", quiet),
                            ("Wait: my successor lands both orders.", quiet),
                            ("Answer, from session 01: may I edit its file?", woke),
                            ("Wait: session 01, my driver, sends the word to build.", woke),
                            ("Wait: session 01, my driver, closes me.", woke), ("Action: type `/9-stop`.", woke)):
            tied()
            self.assertTrue((said := self.finished(move)).startswith(heard), (move, said))
        # A pane opened to test or to help, one driven on a topic, and work under a running drive ask their driver.
        for kept in ({"for": "test"}, {"topic": "its start"}):
            tied(**kept)
            self.assertTrue((said := self.finished(ask)).startswith(woke), (kept, said))
        tied()
        with patch.object(drive, "state", return_value="running"):
            self.assertTrue(self.finished(ask).startswith(woke))
        # I talk with it myself → its ask is mine, and its driver still hears it.
        tied()
        with patch.object(drive, "state", return_value="running"), patch.object(typist, "talking", return_value=True):
            self.assertTrue(self.finished(ask).startswith(woke))
        # A work session, and a team's lead, launched with no word of mine in it → their driver, unless I talk there.
        tied(with_me=False)
        self.assertTrue(self.finished(ask).startswith(woke))
        tied()
        with patch.object(launch, "teams", return_value={"1"}):
            self.assertTrue(self.finished(ask).startswith(woke))
        tied(with_me=False)
        with patch.object(typist, "talking", return_value=True):
            self.assertTrue(self.finished(ask).startswith(quiet))
        # Past the handover threshold, the same ask wakes its driver once, to hand it over.
        tied()
        with patch.object(successor, "due", return_value=(61, 60, True)):
            self.assertTrue(self.finished(ask).startswith(woke))
            self.assertTrue(self.finished(ask).startswith(quiet))

    # Bug: I typed in a team's session, its next ask never woke its lead, and the lead's list of what waits on me left it out.
    def test_a_teams_session_i_just_typed_in_wakes_its_lead_on_its_ask_and_a_lone_one_stays_mine(self):
        import plans
        ask, mine = "Ruling: lock the member's page.", "its row joins your table"
        in_team = patch.object(plans, "team", lambda nn: "01" if nn in ("01", "11") else "")
        # My sentence typed there 40 seconds ago, read from its transcript as the wait reads it.
        for team, heard in ((in_team, "Woke on 11."), (patch.object(plans, "team", return_value=""), "Woke at its limit")):
            for move in (ask, "Wait: you lock the member's page first."):
                with self.subTest(heard, move=move):
                    fresh(self)
                    with team, patch.object(registry, "ROOT", self.work.name), patch.object(transcripts, "turns", READ_TURNS):
                        said = self.finished(move, asked=40)
                        self.assertTrue(typist.talking("11", "01"))
                        self.assertTrue(said.startswith(heard), said)
                        # I alone answer it, heard by its lead or not.
                        self.assertTrue(follow.mine_to_answer("01", "11", successor.taken("01")["11"]))
                        self.assertEqual(mine in said, heard == "Woke on 11.", said)
                        self.wave("11", 1)
                        self.assertEqual(bool(wait_tool.left_open("01", "11", successor.taken("01")["11"])),
                                         heard == "Woke on 11.")

    # Bug: a lead I had told its launcher to drive asked me, its ask read as mine, and its driver slept.
    def test_a_drive_i_ordered_wakes_its_driver_on_each_ask_always(self):
        ask = "Ruling: agree item 7 on session 11's page."

        def said(*words):
            fresh(self)
            self.held["11"].update(ties.tie("01", self.held, True))
            at = lambda i: time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() - 50 + i))
            with open(self.held["01"]["transcript"], "w") as f:
                f.writelines(json.dumps({"type": "user", "timestamp": at(i),
                                         "message": {"role": "user", "content": w}}) + "\n" for i, w in enumerate(words))
        for words, mine in ((["Drive session 11 fully, then tell me."], True), (["Is session 11 idle?"], False),
                               (["Drive session 12."], False), (["Drive session 11.", "Thanks, what is next?"], True),
                               (["Drive session 11.", "Stop driving session 11."], False)):
            said(*words)
            with patch.object(typist, "talking", return_value=True):
                got = self.finished(ask)
                self.assertTrue(got.startswith("Woke on 11." if mine else "Woke at its limit"), (words, got))
                self.assertEqual(successor.taken("01")["11"]["order"], mine)
        # A drive taken before its take kept this reads my words all the same.
        said("Drive session 11 fully, then tell me.")
        successor.take("01", ["11"])
        follow.update("01", successor.path("01"), lambda d: d["11"].pop("order"))
        self.assertFalse(follow.mine_to_answer("01", "11", successor.taken("01")["11"]))
        # My press on a launch row orders it with no words.
        said("Is session 11 idle?")
        successor.take("01", ["11"], pressed=True)
        successor.take("01", ["11"])
        self.assertFalse(follow.mine_to_answer("01", "11", successor.taken("01")["11"]))

    # Bug: I sent a lone session my feedback on its look, and its driver went on answering it.
    def test_a_lone_session_i_speak_to_leaves_its_driver_once_and_a_teams_never_does(self):
        import plans
        stamp = lambda s: time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() + s))
        utc = lambda s: time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() + s))

        def waits() -> str:
            """What its driver's wait says, the driven session still mid-turn."""
            out = io.StringIO()
            with patch.object(finish, "read", return_value=finish.found("working")), redirect_stdout(out), \
                    patch.object(hear, "until", side_effect=lambda check, *a, **k: check()):
                wait_tool.seat_main("01", SID["01"], 0)
            return out.getvalue()

        def heard(line: str, by: str | None = None, *team: tuple) -> str:
            """The same once LINE reached the driven session: mine, or kept as typed BY another, "" a press of mine."""
            fresh(self)
            for p in (patch.object(registry, "ROOT", self.work.name), patch.object(transcripts, "turns", READ_TURNS),
                      *(patch.object(*t) for t in team)):
                p.start()
                self.addCleanup(p.stop)
            successor.take("01", ["11"])
            follow.update("01", successor.path("01"), lambda d: d["11"].update(
                {"taken": stamp(-60), "bookmark": stamp(-50), "order": True}))
            if by is not None:
                typist.note("11", line, by)
            with open(self.held["11"]["transcript"], "w") as f:
                f.write(json.dumps({"type": "user", "timestamp": utc(2), "message": {"role": "user", "content": line}}) + "\n")
            registry.TAILS.pop(self.held["11"]["transcript"], None)
            return waits()
        feedback = "g6/v1 — The spacing between the two steps looks weird."
        for line, by in ((feedback, None), ("g6/v1 · A: look 2", ""), ("Make the steps even, please.", None)):
            with self.subTest(line):
                said = heard(line, by)
                self.assertTrue(said.startswith("Woke on 11."), said)
                self.assertIn("I spoke to it myself at", said)
                self.assertIn('"Drive session 11."', said)
                self.assertEqual(successor.taken("01"), {}, "let go")
                self.assertTrue(waits().startswith("Following and driving nothing."), "told once")
                # Handed back, my older line there never takes it again.
                successor.take("01", ["11"])
                follow.update("01", successor.path("01"), lambda d: d["11"].update({"taken": stamp(3)}))
                self.assertTrue(waits().startswith("Woke at its limit"))
        # One its driver launched: from here it hears only the stop, never a question, or two would answer it.
        heard("/4-prototype")
        follow.launched("01", "11")
        with open(self.held["11"]["transcript"], "a") as f:
            f.write(json.dumps({"type": "user", "timestamp": utc(2), "message": {"role": "user", "content": feedback}}) + "\n")
        registry.TAILS.pop(self.held["11"]["transcript"], None)
        self.assertTrue((said := waits()).startswith("Woke on 11."), said)
        self.assertEqual((successor.taken("01"), follow.launches("01")["11"]["on"]), ({}, follow.STOP))
        # Its driver's line, a lone command, and any other press of mine leave it driven.
        for line, by in (("Make the steps even, please.", "01"), ("/4-prototype", None), ("Go on.", "")):
            with self.subTest(line, by=by):
                self.assertTrue((said := heard(line, by)).startswith("Woke at its limit"), said)
                self.assertIn("11", successor.taken("01"))
        # A team's mission, its lead, and work under a running drive keep their driver.
        for team in ((plans, "team", lambda nn: "10" if nn == "11" else ""), (launch, "teams", lambda held: {"1"}),
                     (drive, "state", lambda nn: "running")):
            with self.subTest(team[1]):
                self.assertTrue((said := heard(feedback, None, team)).startswith("Woke at its limit"), said)
                self.assertIn("11", successor.taken("01"), "kept")

    # Bug: three sessions I had just closed myself woke their driver.
    def test_a_stop_i_typed_wakes_no_driver_and_a_sessions_own_stop_does(self):
        mine = {"type": "user", "message": {"role": "user", "content": "/9-stop"}}
        answered = {"type": "system", "content": f"{transcripts.HOOK_ANSWERED}\nSession 11 successfully stopped. Exiting."}
        own = {"type": "user", "message": {"role": "user", "content": "Build it, then close yourself."}}
        called = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": "9-stop"}}]}}
        for records, heard in (((own, mine, called), ""), ((own, called, answered), ""), ((own, called), "Woke on 11.")):
            fresh(self)
            successor.take("01", ["11"])
            with open(self.held["11"]["transcript"], "w") as f:
                f.write("".join(json.dumps(d) + "\n" for d in records))
            ended, out = self.held.pop("11")["transcript"], io.StringIO()
            with patch.object(transcripts, "by_id", return_value=[ended]), redirect_stdout(out), \
                    patch.object(hear, "until", side_effect=lambda check, *a, **k: check()):
                wait_tool.seat_main("01", SID["01"], 0)
            self.assertTrue(out.getvalue().startswith(heard or "Following and driving nothing."), out.getvalue())
            self.assertEqual(successor.taken("01"), {})


    # Bug: a driver's own /9-stop woke it: a stop ends the session's record first, and its line reaches the
    # transcript only once the hook returns.
    def test_a_stop_typed_into_a_session_wakes_no_driver_as_it_ends(self):
        for how, heard in (("UserPromptSubmit", "Following and driving nothing."), ("PreToolUse", "Woke on 11.")):
            with self.subTest(how):
                fresh(self)
                successor.take("01", ["11"])
                with open(self.held["11"]["transcript"], "w") as f:
                    f.write(json.dumps({"type": "user", "message": {"role": "user", "content": "Build it."}}) + "\n")
                ended, out = self.held["11"]["transcript"], io.StringIO()

                def end(nn, sid, out=out):
                    """The session's record goes, and its driver's wait looks at that very moment."""
                    self.held.pop(nn)
                    with redirect_stdout(out):
                        wait_tool.seat_main("01", SID["01"], 0)
                    return [], ""
                with patch.object(transcripts, "by_id", return_value=[ended]), patch.object(registry, "end", end), \
                        patch.object(registry, "number_of", return_value="11"), \
                        patch.object(stop_hook.waves, "open_wave", return_value=(0, {}, [])), \
                        patch.object(stop_hook, "off_tree", return_value=""), patch.object(stop_hook, "note"), \
                        patch.object(stop_hook.panes, "me", return_value=""), patch.object(stop_hook.panes, "say"), \
                        patch.object(stop_hook.hook, "done"), patch.object(stop_hook.hook, "answering", how), \
                        patch.object(hear, "until", side_effect=lambda check, *a, **k: check()):
                    stop_hook.itself({"session_id": SID["11"]})
                self.assertTrue(out.getvalue().startswith(heard), out.getvalue())
                self.assertEqual(successor.taken("01"), {})


class WatchedTest(Seats):
    """A followed or driven session is never left with nobody watching it."""

    def release(self):
        """successor.py release 01 11: whether it let go, and what it printed."""
        out = io.StringIO()
        with patch.object(sys, "argv", ["successor.py", "release", "01", "11"]), redirect_stdout(out):
            try:
                successor_tool.main()
            except SystemExit as e:
                out.write(str(e.code or ""))
        return "11" not in successor.taken("01"), out.getvalue()

    # Guards: a turn ending with no wait running, so a followed session finishes and nobody sees; a driven session
    # dropped unfinished; a successor skipping, unseen, the turns its predecessor read and never acted on.
    def test_a_followed_or_driven_session_is_never_left_unwatched(self):
        follow.take("01", "10", "a", "b")
        live = {SID["01"]: {"pid": 100}, SID["10"]: {"pid": 200}}
        out = io.StringIO()
        with patch.object(registry, "claude_records", return_value=live), \
                patch.object(unwatched, "waits", return_value=[{"12"}]), \
                patch.object(unwatched.handover, "progress", return_value={}), \
                patch("sys.stdin", io.StringIO(json.dumps({"session_id": SID["01"]}))), redirect_stdout(out):
            unwatched.main()
        said = json.loads(out.getvalue())
        self.assertEqual(said["decision"], "block")
        self.assertIn("session 10", said["reason"])
        self.assertIn(successor.WAIT, said["reason"])
        # As settings.json runs it, it becomes the wait itself, on a woken turn too; a wait already running, it does nothing.
        for covers, became in (([{"12"}], True), ([None], False)):
            ran = []
            with patch.object(registry, "claude_records", return_value=live), \
                    patch.object(unwatched, "waits", return_value=covers), \
                    patch.object(unwatched.handover, "progress", return_value={}), \
                    patch.object(unwatched.os, "execv", side_effect=lambda *a: ran.append(a) or sys.exit(0)), \
                    patch.object(sys, "argv", ["unwatched.py", "arm"]), patch.dict(os.environ), \
                    patch("sys.stdin", io.StringIO(json.dumps({"session_id": SID["01"], "stop_hook_active": True}))), \
                    self.assertRaises(SystemExit):
                unwatched.main()
            self.assertEqual([a[1][-3:] for a in ran], [["wait", "--awake", "--rewake"]] if became else [])
        # A driven session that stopped during the turn, nothing else running: the next wait still tells it.
        # Guards: a mission closing nine seconds after it woke its lead, who then sat idle.
        fresh(self)
        ran = []
        with patch.object(successor, "taken", lambda mm: {"44": {"session": "gone", "title": "44-old", "topic": "", "taken": ""}}), \
                patch.object(registry, "claude_records", return_value={SID["01"]: {"pid": 100}}), \
                patch.object(unwatched, "waits", return_value=[]), \
                patch.object(unwatched.handover, "progress", return_value={}), \
                patch.object(unwatched.os, "execv", side_effect=lambda *a: ran.append(a) or sys.exit(0)), \
                patch.object(sys, "argv", ["unwatched.py", "arm"]), patch.dict(os.environ), \
                patch("sys.stdin", io.StringIO(json.dumps({"session_id": SID["01"]}))), self.assertRaises(SystemExit):
            unwatched.main()
        self.assertEqual(len(ran), 1)
        # A wait for helpers covers no drive.
        wait = "python3 .claude/tools/transcript.py wait"
        table = {110: (100, "/bin/zsh -c snapshot"), 111: (110, f"{wait} /x/a-results.md --all --awake"), 112: (110, wait)}
        with patch.object(unwatched.ports, "table", return_value=table):
            self.assertEqual(unwatched.waits(100), [None])
            del table[112]
            self.assertEqual(unwatched.waits(100), [])
        # A successor reads again what its predecessor read.
        fresh(self)
        follow.take("01", "10", "a", "b")
        follow.read("01", follow.path("01"), {"10": "2026-10-29T17:09:00"}, SID["01"])
        follow.armed("01", follow.path("01"), NEW)
        got = follow.records(follow.path("01"))["10"]
        self.assertEqual(got["bookmark"], "2026-10-29T17:03:00")
        self.assertNotIn("read", got)
        # A full drive let go for no allowed reason is refused.
        fresh(self)
        successor.take("01", ["11"], "")
        let_go, said = self.release()
        self.assertFalse(let_go, said)
        self.assertIn("Refused 11", said)
        # Guards: a follow refused a session that drove others, and released once it launched them:
        # a waves follow is taken, and kept, while its main session drives others.
        fresh(self)
        successor.take("10", ["11"], "")
        with open(self.held["12"]["transcript"], "w") as f:
            f.write(json.dumps({"type": "user", "message": {"role": "user",
                                                            "content": "Be my advisor, and follow session 10."}}) + "\n")
        registry.TAILS.pop(self.held["12"]["transcript"], None)
        self.assertEqual(follow_tool.refused("12", "10", "follow session 10."), "")
        follow.take("12", "10", "its waves", "it stops", on_waves=True)
        out = io.StringIO()
        with patch.object(finish, "read", return_value=finish.found("asking", "2026-10-29T17:10:00", move="Ruling: x.")), \
                patch.object(hear, "until", side_effect=lambda check, *a, **k: check()), redirect_stdout(out):
            wait_tool.seat_main("12", SID["12"], 0)
        said = out.getvalue()
        self.assertTrue(said.startswith("Woke on 10."), said)
        self.assertIn("10 · asking · Ruling: x.", said)
        self.assertIn("10", follow.following("12"))


if __name__ == "__main__":
    unittest.main()
