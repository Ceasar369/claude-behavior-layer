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
import registry  # noqa: E402
import successor  # noqa: E402
import transcripts  # noqa: E402


def tool(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


wait_tool = tool("transcript_tool_test", os.path.join(HERE, "transcript.py"))
follow_tool = tool("follow_tool_test", os.path.join(HERE, "follow.py"))
unwatched = tool("unwatched_test", os.path.join(os.path.dirname(HERE), "hooks", "unwatched.py"))
successor_tool = tool("successor_tool_test", os.path.join(HERE, "successor.py"))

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
    def said(self, *words):
        """Seat 01's transcript: each of my words, one turn each, then its own reply."""
        with open(self.held["01"]["transcript"], "w") as f:
            for w in words:
                f.write(json.dumps({"type": "user", "message": {"role": "user", "content": w}}) + "\n")
                f.write(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "ok"}]}})
                        + "\n")

    # Guards: a seat following another on a skill's step, not on my words; a driver typing
    # into, or closing, another session that took a driven one's number; a resume line typed into a drive I paused.
    def test_a_seat_follows_or_drives_only_on_my_words_and_only_the_same_session(self):
        """Only my words take a follow."""
        self.said("Launch team 10's row.", "/follow 12")
        self.assertIn("only on my words", follow_tool.refused("01", "12", ""))
        # Words I never typed, and words of mine naming another session, take none.
        self.assertIn("only on my words", follow_tool.refused("01", "12", "Please watch session 12."))
        self.assertIn("only on my words", follow_tool.refused("01", "12", "Launch team 10's row."))
        self.assertEqual(follow_tool.refused("01", "12", "/follow 12"), "")
        # A paused drive is never typed into.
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

    # Guards: my "yes" to a Ruling asking a follow was refused, and its seat asked me to type the follow again.
    def test_my_yes_to_a_ruling_naming_a_follow_takes_it(self):
        """My yes takes the follow its Ruling named, and no other; a yes to no Ruling takes none."""
        ruling = "Ruling: say yes, and I follow sessions 10 and 12."
        with open(self.held["01"]["transcript"], "w") as f:
            f.write(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": ruling}]}})
                    + "\n")
            f.write(json.dumps({"type": "user", "message": {"role": "user", "content": "yes"}}) + "\n")
        asked = "I follow sessions 10 and 12"
        self.assertEqual(follow_tool.refused("01", "10", asked), "")
        self.assertEqual(follow_tool.refused("01", "12", asked), "")
        self.assertIn("only on my words", follow_tool.refused("01", "11", asked))
        self.said("yes")
        self.assertIn("only on my words", follow_tool.refused("01", "10", asked))

    # Guards: "keep an eye on" a session was refused, since it held no word follow;
    # and my launch message's follow, hidden by my next message.
    def test_my_own_wording_takes_a_follow_through_my_later_messages(self):
        self.said("Please keep an eye on  session 12.\nSession 11 stays out.", "Thanks.", "I think this file is written.")
        self.assertEqual(follow_tool.refused("01", "12", "keep an eye on session 12"), "")
        self.assertIn("only on my words", follow_tool.refused("01", "11", "keep an eye on session 12"))
        # A title names its session; its digits, and a path's, name none.
        self.held["10"]["title"] = "10-block-12-thinker"
        self.said("Be my advisor on block-12-thinker alone. Read waves/12/a.md. Follow it.")
        named = "my advisor on block-12-thinker alone. Read waves/12/a.md. Follow it."
        self.assertEqual(follow_tool.refused("01", "10", named), "")
        self.assertIn("only on my words", follow_tool.refused("01", "12", named))
        # A number names the session holding it when I typed, never a later one.
        with open(self.held["01"]["transcript"], "w") as f:
            f.write(json.dumps({"type": "user", "timestamp": "2026-10-28T12:00:00.000Z",
                                "message": {"role": "user", "content": "Follow session 12."}}) + "\n")
        self.assertIn("only on my words", follow_tool.refused("01", "12", "Follow session 12."))

    # Guards: a follow my sent file asked was refused until I typed it again, its session unheard for half an hour.
    def test_a_file_my_message_names_asks_a_follow_as_i_sent_it(self):
        brief = os.path.join(self.work.name, "brief.md")
        with open(brief, "w") as f:
            f.write("Read the shared file first. Follow session 12.\n")
        sent = time.mktime((2026, 10, 29, 17, 0, 0, 0, 0, -1))
        line = {"type": "user", "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(sent)),
                "message": {"role": "user", "content": f"Read {brief} whole, then do what it says."}}
        with open(self.held["01"]["transcript"], "w") as f:
            f.write(json.dumps(line) + "\n")
        with patch.object(registry, "ROOT", self.work.name):
            os.utime(brief, (sent - 60, sent - 60))
            self.assertEqual(follow_tool.refused("01", "12", "Follow session 12."), "")
            self.assertIn("only on my words", follow_tool.refused("01", "11", "Follow session 11."))
            # Written again since I sent it, it is no longer what I sent.
            os.utime(brief, (sent + 60, sent + 60))
            self.assertIn("only on my words", follow_tool.refused("01", "12", "Follow session 12."))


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

    def wave(self, nn, k):
        os.makedirs(os.path.join(registry.folder(nn), registry.WAVES), exist_ok=True)
        with open(os.path.join(registry.folder(nn), registry.WAVES, f"wave-{k}.md"), "w") as f:
            f.write("sent:\n\n## 1 · An item\n")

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

    # Guards: a session reading red for minutes after I had done what its Action asked.
    def test_a_turn_finished_after_my_advisors_action_naming_it_wakes_it_and_no_other(self):
        self.spoke("01", ("user", "Advise me.", 0), ("assistant", "**Your move**\n\nAction: send that yes to session 10.", 300),
                   ("end", "", 301))
        said = self.waited(240)
        self.assertTrue(said.startswith("Woke on 10."), said)
        self.assertIn("Your Action named it", said)
        # Quiet unless my advisor's Action names that session, and came first.
        for move, at in (("Wait: session 10 speaks next.", 300), ("Action: press Launch on 1100.", 300),
                         ("Ruling: I ready a fresh writer for seat 10.", 300), ("Action: send that yes to session 11.", 300),
                         ("Action: send that yes to session 10.", 700)):
            with self.subTest(move, at=at):
                self.spoke("01", ("user", "Advise me.", 0), ("assistant", f"**Your move**\n\n{move}", at), ("end", "", at + 1))
                said = self.waited(240)
                self.assertTrue(said.startswith("Woke at its limit"), said)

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
        for kind, move in (("waits", "Wait: the next mission closes."), ("done", "Wait for session 01's review.")):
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

    def finished(self, move: str, asked: int = 60, ended: bool = False, wakes: bool = True) -> str:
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
                           {"type": "text", "text": f"The report is written.\n\n**Your move**\n{move}"}]}},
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
        with patch.object(successor, "typed_by", return_value={"Run /session-report as the mission says, then wait."}):
            self.assertTrue(self.finished(own, asked=40, ended=True).startswith("Woke on 11."))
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
