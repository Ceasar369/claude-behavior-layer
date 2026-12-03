#!/usr/bin/env python3
"""Check what would pass unseen in follows, drives and their one wait, on seats in a folder of their own, never a real
seat."""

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


class RecordsTest(Seats):
    # Guards: a successor skipping, unseen, the turns its predecessor read and never acted on.
    def test_a_successor_reads_again_what_its_predecessor_read(self):
        follow.take("01", "10", "a", "b")
        follow.read("01", follow.path("01"), {"10": "2026-10-29T17:09:00"}, SID["01"])
        follow.armed("01", follow.path("01"), NEW)
        got = follow.records(follow.path("01"))["10"]
        self.assertEqual(got["bookmark"], "2026-10-29T17:03:00")
        self.assertNotIn("read", got)


class DriveTest(Seats):
    # Guards: a driver typing into, or closing, another session that took a driven one's number.
    def test_a_reused_number_is_never_shown_driven(self):
        successor.take("01", ["11"], "t")
        self.assertEqual(successor.drivers(), {"11": "01"})
        self.claim("11", NEW)
        self.assertEqual(successor.drivers(), {})
        # Nor followed: another session on 10 is another one, even with the same title.
        follow.take("01", "10", "a", "b")
        self.claim("10", NEW)
        self.assertEqual(follow.following("01"), {})

    def said(self, *words):
        """Seat 01's transcript: each of my words, one turn each, then its own reply."""
        with open(self.held["01"]["transcript"], "w") as f:
            for w in words:
                f.write(json.dumps({"type": "user", "message": {"role": "user", "content": w}}) + "\n")
                f.write(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "ok"}]}})
                        + "\n")

    # Guards: 17 November, session 01 followed session 60 on a skill's step, not on my words.
    def test_a_follow_my_latest_words_never_asked_is_refused(self):
        """Session 01 followed session 60 on a skill's step, on 17 November. Only my words take one."""
        self.assertIn("only on my words", follow_tool.refused("01", "12"))
        self.said("Follow session 12.", "Launch team 10's row.")
        self.assertIn("only on my words", follow_tool.refused("01", "12"))
        self.said("Launch team 10's row.", "/follow 12")
        self.assertEqual(follow_tool.refused("01", "12"), "")
        self.said("follow 10 and 12 till they report")
        self.assertEqual(follow_tool.refused("01", "10"), "")
        self.assertIn("only on my words", follow_tool.refused("01", "11"))


class CapTest(Seats):
    # Guards: a resume line typed into a drive I paused.
    def test_a_paused_drive_is_never_typed_into(self):
        follow.take("01", "10", "a", "b")
        with patch.object(drive, "state", return_value="paused"), patch.object(registry, "tail", return_value=[]):
            self.assertEqual(finish.driving(), {})


class WaitTest(Seats):
    def run_wait(self, kinds, move=""):
        """The one wait, its finishes read off `kinds`, every hear answered at once."""
        def read(n, mark=""):
            k = kinds.get(n, "working")
            return finish.found(k, "2026-10-29T17:10:00" if k in ("asking", "done") else None, move=move)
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

    # Guards: 19 November, session 06 kept waking while its main session drove other sessions.
    def test_a_helper_whose_main_session_takes_a_drive_is_released_once(self):
        """Session 06 kept waking while its main session, 01, drove 50, 60 and 70, on 19 November."""
        follow.take("12", "10", "its waves", "it stops", on_waves=True)
        successor.take("10", ["11"], "")
        out = io.StringIO()
        with patch.object(finish, "read", return_value=finish.found("asking", "2026-10-29T17:10:00", move="Ruling: x.")), \
                patch.object(hear, "until", side_effect=lambda check, *a, **k: check()), redirect_stdout(out):
            wait_tool.seat_main("12", SID["12"], 0)
        said = out.getvalue()
        self.assertTrue(said.startswith("Woke on 10."), said)
        self.assertIn("State: it drives session 11. The wait released it: wait for my call.", said)
        self.assertTrue(said.rstrip().endswith("Following and driving nothing."))
        self.assertEqual(follow.records(follow.path("12")), {})

    # Guards: Wave 13, item 41, S15: a waves follow stayed silent on a Ruling asked in chat, with no wave.
    def test_a_waves_follow_wakes_on_a_move_asking_me_with_no_new_wave(self):
        for move in ("Ruling: keep the plan.", "Action: press Launch on 1100.", "Answer: which account?"):
            with self.subTest(move):
                follow.take("01", "10", "its waves", "it stops", on_waves=True)
                # Each move is new: what the run before read is dropped.
                follow.update("01", follow.path("01"), lambda d: (d["10"].pop("read", None), d["10"].update(
                    {"bookmark": "2026-10-29T17:05:00", "wave": 0})))
                said = self.run_wait({"10": "asking"}, move=move)
                self.assertTrue(said.startswith("Woke on 10."), said)
                self.assertIn(f"10 · asking · {move}", said)

    def test_a_waves_follow_stays_quiet_on_a_move_asking_me_nothing(self):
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

    # Guards: 2 December, session 02 read red for 26 then 44 minutes after I had done what its Action asked.
    def test_a_turn_finished_after_my_advisors_action_naming_it_wakes_it(self):
        self.spoke("01", ("user", "Advise me.", 0), ("assistant", "**Your move**\n\nAction: send that yes to session 10.", 300),
                   ("end", "", 301))
        said = self.waited(240)
        self.assertTrue(said.startswith("Woke on 10."), said)
        self.assertIn("Your Action named it", said)

    def test_a_wait_stays_quiet_unless_my_advisors_action_names_that_session_and_came_first(self):
        for move, at in (("Wait: session 10 speaks next.", 300), ("Action: press Launch on 1100.", 300),
                         ("Ruling: I ready a fresh writer for seat 10.", 300), ("Action: send that yes to session 11.", 300),
                         ("Action: send that yes to session 10.", 700)):
            with self.subTest(move, at=at):
                self.spoke("01", ("user", "Advise me.", 0), ("assistant", f"**Your move**\n\n{move}", at), ("end", "", at + 1))
                said = self.waited(240)
                self.assertTrue(said.startswith("Woke at its limit"), said)

    # Guards: 2 December, session 05's Ruling at 15:26:01 was overtaken by a message and never reached its advisor.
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

    def test_an_ask_already_read_never_wakes_again(self):
        self.spoke("10", ("user", "go", 100), ("assistant", "**Your move**\n\nRuling: I reword thirteen openings.", 200),
                   ("end", "", 200), ("user", "Yes.", 201), ("assistant", "**Your move**\n\nWait: team 30 builds.", 600),
                   ("end", "", 600))
        self.assertTrue(self.waited(200).startswith("Woke at its limit"))

    # Guards: a driver woken again on an ask it already read, and typed no answer to.
    def test_a_driven_turn_repeating_the_move_already_read_never_wakes_its_driver(self):
        """Session 71 asked "rule items 12 to 15" again, and woke 01 on what it had read, on 19 November."""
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

    # Guards: 27 November, session 20 asked to close seat 21 again, for another mission, and its driver never woke.
    def test_a_lead_asking_the_same_words_for_another_session_on_a_number_wakes_its_driver(self):
        """Session 20 asked "I close session 21" for A1 at 17:39, then for C1 at 18:11, word for word, and
        session 13 never woke, on 27 November."""
        move = "Ruling: I close session 12; its watcher note is handled."
        successor.take("11", ["12"], "")
        self.read_once("asking", move)
        kept = lambda: successor.taken("01")["11"]
        with patch.object(transcripts, "last_said", return_value=("", {}, move)):
            self.assertTrue(follow.held("01", "11", kept()))
        # The same ask, the same session on 12: nothing new, as 19 November's guard keeps it.
        self.assertTrue(self.run_wait({"11": "asking"}, move=move).startswith("Woke at its limit"))
        # Session 11 closed 12, and launched its next mission on that number.
        successor.release("11", ["12"])
        self.claim("12", NEW)
        successor.take("11", ["12"], "")
        follow.update("01", successor.path("01"), lambda d: d["11"].update({"bookmark": "2026-10-29T17:05:00"}))
        with patch.object(transcripts, "last_said", return_value=("", {}, move)):
            self.assertFalse(follow.held("01", "11", kept()))
        self.assertTrue(self.run_wait({"11": "asking"}, move=move).startswith("Woke on 11."))

    # Guards: a session asking again, word for word, after its driver's typed answer, and waking nobody for good.
    def test_an_ask_repeated_after_its_drivers_typed_answer_wakes_its_driver(self):
        move = "Ruling: I delete the stale lines."
        self.read_once("asking", move)
        kept = lambda: successor.taken("01")["11"]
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
        follow.update("01", successor.path("01"), lambda d: d["11"].pop("read", None))
        with patch.object(transcripts, "turns", return_value=turns), \
                patch.object(transcripts, "last_said", return_value=("", {}, move)):
            self.assertFalse(follow.held("01", "11", kept()))

    def read_once(self, kind, move):
        """Driver 01 woke on 11's finish and armed again: its move and work are read."""
        successor.take("01", ["11"], "")
        self.assertTrue(self.run_wait({"11": kind}, move=move).startswith("Woke on 11."))
        follow.armed("01", successor.path("01"), SID["01"])
        follow.update("01", successor.path("01"), lambda d: d["11"].update({"bookmark": "2026-10-29T17:05:00"}))

    # Guards: 19 November, session 71 closed its wave and its driver, session 70, never woke.
    def test_a_driven_turn_closing_its_wave_wakes_its_driver_whatever_its_move(self):
        """Session 71 closed wave 1 at 16:02 on 70's move already read, and 70 never woke, on 19 November."""
        move = "Action: tell session 70 D1 is complete. Its report: `.claude/state/sessions/71/report.md`."
        self.wave("11", 1)
        self.read_once("asking", move)
        with open(os.path.join(registry.folder("11"), registry.WAVES, "wave-1.md"), "w") as f:
            f.write("sent: 2026-10-29T17:06:00\nclosed: 2026-10-29T17:09:00\n\n## 1 · An item\n")
        self.assertTrue(self.run_wait({"11": "asking"}, move=move).startswith("Woke on 11."))


class DrivenFinishTest(Seats):
    """A driven session's real transcript, read by the real finish: its turn
    over, nothing it sent to the background running, its move a Wait."""

    def finished(self, move: str) -> str:
        """Session 11 answers my last words, its turn over on MOVE, then the
        one wait, driven by 01, runs as session-control arms it."""
        utc = lambda s: time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() - s))
        with open(self.held["11"]["transcript"], "w") as f:
            for d in ({"type": "user", "uuid": "u1", "parentUuid": None, "timestamp": utc(60),
                       "message": {"role": "user", "content": "Run /session-report as the mission says, then wait."}},
                      {"type": "assistant", "uuid": "a1", "parentUuid": "u1", "timestamp": utc(30),
                       "message": {"role": "assistant", "content": [
                           {"type": "text", "text": f"The report is written.\n\n**Your move**\n{move}"}]}},
                      {"type": "system", "subtype": "turn_duration", "uuid": "s1", "parentUuid": "a1",
                       "timestamp": utc(30)}):
                f.write(json.dumps(d) + "\n")
        registry.TAILS.pop(self.held["11"]["transcript"], None)
        successor.take("01", ["11"])
        follow.update("01", successor.path("01"), lambda d: d["11"].update(
            {"bookmark": time.strftime(wait_tool.STAMP, time.localtime(time.time() - 45))}))
        out = io.StringIO()
        live = {SID["11"]: {"status": "idle", "pid": 999999, "startedAt": 0}}
        with patch.object(registry, "claude_records", return_value=live), \
                patch.object(hear, "until", side_effect=lambda check, *a, **k: check()), \
                patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": SID["01"]}), redirect_stdout(out):
            wait_tool.seat_main("01", SID["01"], 0)
        return out.getvalue()

    # Guards: 13 November, session 61 had finished, read as working forever, and its driver never woke.
    def test_a_finish_waiting_on_its_own_stop_wakes_its_driver(self):
        # Session 61's own words, at 18:15 on 13 November: they once read
        # working forever, and its driver never woke.
        said = self.finished("Wait: nothing is running. Session 11 is finished. "
                             "Stop it with `/9-session-stop` when you are done.")
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn("State: done", said)

    # Guards: 19 November, session 44 read as idle and its driver, session 40, never woke.
    def test_a_turn_ending_on_a_wait_naming_its_driver_wakes_it_at_once(self):
        # Session 44's own words, at 18:02 on 19 November: they once read
        # idle, and its driver, session 40, never woke.
        said = self.finished("Wait: session 01, your team lead, checks D4 next. "
                             "Then it brings you both unhomed requests.")
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn("State: waits", said)
        follow.armed("01", successor.path("01"), SID["01"])
        self.assertEqual(successor.taken("01")["11"]["move"],
                         "wait: session 01, your team lead, checks d4 next. then it brings you both unhomed requests.")

    # Guards: 19 November, session 40's wait on its own missions woke its driver for nothing.
    def test_a_wait_naming_only_its_own_missions_stays_quiet(self):
        # Session 40's own words, at 18:21 on 19 November: its driver, session
        # 01, woke on them at 18:24, for nothing it had to do.
        said = self.finished("Wait: sessions 42 and 43 work. I answer each as their lead.")
        self.assertTrue(said.startswith("Woke at its limit"), said)
        with open(os.path.join(registry.folder("01"), "wakes.log")) as f:
            self.assertIn("quiet · 11 waits", f.read())

    # Guards: the incident of 27 November: session 08's "your" named its driver, 01, which never woke.
    def test_a_wait_naming_no_session_wakes_its_driver(self):
        # Session 08's own words, at 21:04 on 27 November: it and session 01
        # then waited on each other until 21:08.
        said = self.finished("Wait: your last step on the kept set comes next.")
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn("State: waits", said)

    # Guards: a wait on its own command still running woke its driver for nothing.
    def test_a_wait_naming_no_session_on_its_own_command_stays_quiet(self):
        with patch.object(follow, "working", return_value=True):
            said = self.finished("Wait: its proof runs, near 16:09.")
        self.assertTrue(said.startswith("Woke at its limit"), said)


class HoldTest(Seats):
    # Guards: a turn ending with no wait running, so a followed session finishes and nobody sees.
    def test_a_follower_with_no_wait_is_held_once(self):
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

    def test_a_wait_for_helpers_covers_no_drive(self):
        wait = "python3 .claude/tools/transcript.py wait"
        table = {110: (100, "/bin/zsh -c snapshot"), 111: (110, f"{wait} /x/a-results.md --all --awake"), 112: (110, wait)}
        with patch.object(unwatched.ports, "table", return_value=table):
            self.assertEqual(unwatched.waits(100), [None])
            del table[112]
            self.assertEqual(unwatched.waits(100), [])


class LetGoTest(Seats):
    """A seat lets a driven session go only as session-control allows."""

    def release(self):
        """successor.py release 01 11: whether it let go, and what it printed."""
        out = io.StringIO()
        with patch.object(sys, "argv", ["successor.py", "release", "01", "11"]), redirect_stdout(out):
            try:
                successor_tool.main()
            except SystemExit as e:
                out.write(str(e.code or ""))
        return "11" not in successor.taken("01"), out.getvalue()

    # Guards: a driven session dropped unfinished, with nobody left watching it.
    def test_a_full_drive_let_go_for_no_allowed_reason_is_refused(self):
        successor.take("01", ["11"], "")
        let_go, said = self.release()
        self.assertFalse(let_go, said)
        self.assertIn("Refused 11", said)


if __name__ == "__main__":
    unittest.main()
