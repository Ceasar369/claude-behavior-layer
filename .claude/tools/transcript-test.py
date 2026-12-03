#!/usr/bin/env python3
"""Check that the one wait never loses a finish its seat never read, on seats in a folder of their own, never a real
seat."""

import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(os.path.dirname(HERE), "lib")
sys.path.insert(0, LIB)
import context  # noqa: E402
import drive  # noqa: E402
import finish  # noqa: E402
import follow  # noqa: E402
import hear  # noqa: E402
import ports  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402
import transcripts  # noqa: E402
import wake  # noqa: E402

spec = importlib.util.spec_from_file_location("transcript_tool_d3", os.path.join(HERE, "transcript.py"))
wait_tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wait_tool)

SID = {"01": "aaaaaaaa-0000-0000-0000-000000000001", "11": "aaaaaaaa-0000-0000-0000-000000000011",
       "12": "aaaaaaaa-0000-0000-0000-000000000012"}
NEW = "bbbbbbbb-0000-0000-0000-000000000011"
TURNS = [("User", "17:00", ["go"], "2026-10-29T17:00:00"),
         ("Session 11", "17:03", ["done it"], "2026-10-29T17:03:00")]
# A background wait's output file, as Claude Code opens it, and as a seat may name it.
OUT = "/private/tmp/claude-501/-Users-x/aaaa/tasks/b1wait.output"
SHORT = "/tmp/claude-501/-Users-x/aaaa/tasks/b1wait.output"
TOLD = "told before, never read"


def utc(epoch: float) -> str:
    """A transcript record's time."""
    return time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(epoch))


class Seat(unittest.TestCase):
    """Seat 01 drives 11 and 12, in a folder of its own."""

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.held = {n: {"number": n, "title": f"{n}-test", "session_id": SID[n],
                         "transcript": os.path.join(self.work.name, f"{SID[n]}.jsonl"),
                         "claimed": "2026-10-29T16:00:00"} for n in SID}
        for n, rec in self.held.items():
            os.makedirs(os.path.join(self.work.name, n), exist_ok=True)
            with open(rec["transcript"], "w") as f:
                f.write("{}\n")
            with open(os.path.join(self.work.name, n, registry.RECORD), "w") as f:
                json.dump(rec, f)
        for p in (patch.object(registry, "WORK", self.work.name),
                  patch.object(registry, "entries", side_effect=lambda: self.held),
                  patch.object(registry, "claude_records", return_value={}),
                  patch.object(transcripts, "turns", return_value=TURNS),
                  patch.object(drive, "state", return_value="")):
            p.start()
            self.addCleanup(p.stop)
        self.out = OUT

    def run_wait(self, kinds: dict) -> str:
        """The one wait of seat 01, each finish read off `kinds`, its output
        sent to self.out, every hear answered at once."""
        def read(n, mark=""):
            k = kinds.get(n, "working")
            return finish.found(k, "2026-10-29T17:10:00" if k == "done" else None,
                                move="Action: stop this session." if k == "done" else "")
        said = io.StringIO()
        with patch.object(finish, "read", side_effect=read), \
                patch.object(hear, "until", side_effect=lambda check, *a, **k: check()), \
                patch.object(wake, "output", create=True, side_effect=lambda: self.out), redirect_stdout(said):
            wait_tool.seat_main("01", SID["01"], 0)
        return said.getvalue()

    def seat_calls(self, *calls):
        """Seat 01's transcript: each (seconds from now, command) as one Bash tool call."""
        now = time.time()
        with open(self.held["01"]["transcript"], "w") as f:
            for i, (after, command) in enumerate(calls):
                f.write(json.dumps({"type": "assistant", "uuid": f"a{i}", "timestamp": utc(now + after),
                                    "message": {"role": "assistant", "content": [
                                        {"type": "tool_use", "id": f"t{i}", "name": "Bash",
                                         "input": {"command": command}}]}}) + "\n")

    def log(self) -> str:
        with open(os.path.join(registry.folder("01"), wake.LOG)) as f:
            return f.read()


class UnreadTest(Seat):
    # Guards: 30 November, seat 20's stray wait woke on 23's done at 18:19:42, nobody read it, and the next arm lost it.
    def test_a_wait_armed_after_an_unread_wake_repeats_its_finish(self):
        """Seat 20's stray wait woke on session 23's done at 18:19:42. Its
        next wait, armed at 18:19:50, never told it, on 30 November."""
        successor.take("01", ["11"])
        self.assertTrue(self.run_wait({"11": "done"}).startswith("Woke on 11."))
        # The seat named the file only before the wake: that read an older wake.
        self.seat_calls((-60, f"head -3 {OUT}"), (5, "python3 .claude/tools/transcript.py wait --awake"))
        said = self.run_wait({"11": "done"})
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn(f"11 · done · {TOLD}", said)
        self.assertIn(f"unread · 11 told in {OUT}", self.log())

    def test_output_sent_nowhere_is_never_read(self):
        self.out = "/dev/null"
        successor.take("01", ["11"])
        self.assertTrue(self.run_wait({"11": "done"}).startswith("Woke on 11."))
        # Naming /dev/null for another command reads nothing.
        self.seat_calls((5, "ls nothing 2>/dev/null; cat /dev/null"))
        said = self.run_wait({"11": "done"})
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn(TOLD, said)


class ReadTest(Seat):
    def test_a_wake_read_then_armed_again_never_repeats(self):
        successor.take("01", ["11"])
        self.assertTrue(self.run_wait({"11": "done"}).startswith("Woke on 11."))
        # The seat named it without /private, as Claude Code's own line names it.
        self.seat_calls((5, f"head -3 {SHORT}; grep -n State: {SHORT}"))
        said = self.run_wait({"11": "done"})
        self.assertTrue(said.startswith("Woke at its limit"), said)
        self.assertEqual(successor.taken("01")["11"]["bookmark"], "2026-10-29T17:10:00")
        # Read once, it never wakes twice.
        self.assertTrue(self.run_wait({"11": "done"}).startswith("Woke at its limit"))

    def test_one_finish_told_again_then_read_never_wakes_a_third_time(self):
        successor.take("01", ["11"])
        self.run_wait({"11": "done"})
        # The repeat goes to a second file, the one the seat then reads.
        self.out = OUT.replace("b1wait", "b2wait")
        self.assertIn(TOLD, self.run_wait({"11": "done"}))
        self.seat_calls((5, f"cat {self.out}"))
        self.out = OUT.replace("b1wait", "b3wait")
        self.assertTrue(self.run_wait({"11": "done"}).startswith("Woke at its limit"))

    def test_several_sessions_in_one_wake_follow_that_wakes_read(self):
        successor.take("01", ["11", "12"])
        self.assertTrue(self.run_wait({"11": "done", "12": "done"}).startswith("Woke on 11, 12."))
        said = self.run_wait({"11": "done", "12": "done"})
        self.assertTrue(said.startswith("Woke on 11, 12."), said)
        self.assertIn(f"11 · done · {TOLD}", said)
        self.assertIn(f"12 · done · {TOLD}", said)
        self.seat_calls((5, f"head {OUT}"))
        self.assertTrue(self.run_wait({"11": "done", "12": "done"}).startswith("Woke at its limit"))


class PastTest(Seat):
    """Seat 01 leads the plan 11 is a mission of. 12 is no mission of it."""

    def setUp(self):
        super().setUp()
        self.pct = {"11": 57, "12": 90}
        with open(os.path.join(registry.folder("01"), "stages.json"), "w") as f:
            json.dump({"stages": [{"name": "A", "missions": [
                {"id": "A1", "name": "test", "session": "11", "title": "11-test"}]}]}, f)
        for p in (patch.object(context, "percent", side_effect=lambda rec, live: self.pct[rec["number"]]),
                  patch.object(wait_tool, "turns", return_value=TURNS)):
            p.start()
            self.addCleanup(p.stop)
        successor.take("01", ["11", "12"])

    # Guards: 3 December, wave 8 item 26: a mission drifting past 55% of its context, told to nobody.
    def test_a_working_mission_past_55_wakes_its_lead_once(self):
        self.pct["11"] = 54
        self.assertTrue(self.run_wait({}).startswith("Woke at its limit"))
        self.pct["11"] = 55
        said = self.run_wait({})
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn("11 · working, 55% of its context", said)
        self.assertNotIn("Woke on 12", said)
        # Its last turn alone, never its history.
        self.assertIn("done it", said)
        self.assertNotIn("## 1 ·", said)
        # Read once, it never wakes twice, however full it grows.
        self.seat_calls((5, f"cat {OUT}"))
        self.pct["11"] = 69
        self.assertTrue(self.run_wait({}).startswith("Woke at its limit"))
        self.assertTrue(self.run_wait({}).startswith("Woke at its limit"))

    def test_a_wake_past_55_never_read_is_told_again(self):
        self.assertTrue(self.run_wait({}).startswith("Woke on 11."))
        self.assertTrue(self.run_wait({}).startswith("Woke on 11."))

    def test_its_finish_wakes_as_its_finish(self):
        said = self.run_wait({"11": "done"})
        self.assertIn("11 · done · Action: stop this session.", said)

    def test_a_handed_over_missions_next_session_wakes_afresh(self):
        self.run_wait({})
        self.seat_calls((5, f"cat {OUT}"))
        self.held["11"] = {**self.held["11"], "session_id": NEW}
        with patch.object(follow, "same", return_value=True):
            self.assertTrue(self.run_wait({}).startswith("Woke on 11."))

    def test_a_session_i_drive_outside_a_plan_wakes_nobody(self):
        os.remove(os.path.join(registry.folder("01"), "stages.json"))
        self.assertTrue(self.run_wait({}).startswith("Woke at its limit"))


class AsTodayTest(Seat):
    def test_a_stopped_or_reused_session_is_released_as_today(self):
        successor.take("01", ["11", "12"])
        del self.held["11"]
        self.held["12"] = {**self.held["12"], "session_id": NEW}
        with open(os.path.join(registry.folder("12"), registry.RECORD), "w") as f:
            json.dump(self.held["12"], f)
        said = self.run_wait({})
        self.assertIn("State: stopped. The wait released it.", said)
        self.assertIn("another session holds 12 now", said)
        self.assertEqual(successor.taken("01"), {})
        self.assertEqual(self.run_wait({}), "Following and driving nothing.\n")

    def test_a_gone_session_wakes_once_as_today(self):
        successor.take("01", ["11"])
        with patch.object(wait_tool, "GRACE", 0):
            said = self.run_wait({"11": "gone"})
            self.assertTrue(said.startswith("Woke on 11."), said)
            said = self.run_wait({"11": "gone"})
        self.assertTrue(said.startswith("Woke at its limit"), said)
        self.assertNotIn(TOLD, said)

    def test_no_path_found_behaves_as_today_and_says_so(self):
        self.out = ""
        successor.take("01", ["11"])
        self.assertTrue(self.run_wait({"11": "done"}).startswith("Woke on 11."))
        self.assertTrue(self.run_wait({"11": "done"}).startswith("Woke at its limit"))
        self.assertIn("output · no path found, read as today", self.log())


class AllTest(Seat):
    """wait --all: several helpers launched together wake their thinker once."""

    def setUp(self):
        super().setUp()
        self.paths = [os.path.join(self.work.name, f) for f in ("a-results.md", "b-results.md")]
        self.marks = dict.fromkeys(self.paths, "")
        self.names("11", "12")

    def names(self, *numbers):
        for p, n in zip(self.paths, numbers):
            with open(p, "w") as f:
                f.write(f"Session {n}\n\nThe lot is edited.\n")

    def read(self, kinds: dict):
        def read(n, mark=""):
            k = kinds.get(n, "working")
            return finish.found(k, "2026-10-29T17:10:00" if k not in ("working", "gone") else None,
                                move="Wait: session 01 reads my results.")
        return patch.object(finish, "read", side_effect=read)

    def waits(self, kinds: dict) -> dict | None:
        """Each helper's finish as wait_all() ends on it, None while it still waits."""
        with self.read(kinds):
            got, who, late = wait_tool.wait_all(self.paths, self.marks, 0.2)
        return None if late else {who[p]: f["kind"] for p, f in got.items()}

    def test_one_finish_of_two_wakes_nobody(self):
        self.assertIsNone(self.waits({"11": "waits"}))

    def test_the_last_finish_wakes_once_whatever_kind_each_is(self):
        for kinds in ({"11": "waits", "12": "asking"}, {"11": "done", "12": "stopped"}):
            self.assertEqual(self.waits(kinds), kinds)

    def test_a_helper_that_cannot_go_on_wakes_at_once(self):
        for kind in ("blocked", "gone", "full", "error"):
            self.assertEqual(self.waits({"11": kind}), {"11": kind, "12": "working"}, kind)

    def test_a_capped_helper_is_waited_for(self):
        self.assertIsNone(self.waits({"11": "waits", "12": "capped"}))

    def test_a_finish_already_read_is_not_counted_again(self):
        self.marks[self.paths[0]] = "2026-10-29T17:10:00"
        self.assertIsNone(self.waits({"11": "waits", "12": "waits"}))

    def test_a_helper_launched_after_the_wait_began_is_heard(self):
        os.remove(self.paths[1])
        self.assertIsNone(self.waits({"11": "waits", "12": "waits"}))
        late = threading.Timer(0.3, self.names, ("11", "12"))
        late.start()
        self.addCleanup(late.join)
        with self.read({"11": "waits", "12": "waits"}):
            got, who, timed_out = wait_tool.wait_all(self.paths, self.marks, 10)
        self.assertEqual((sorted(who.values()), timed_out), (["11", "12"], False))

    def test_its_words_name_each_helper_and_carry_no_turn(self):
        said = io.StringIO()
        with self.read({"11": "waits"}), redirect_stdout(said):
            os.remove(self.paths[1])
            got, who, _ = wait_tool.wait_all(self.paths, self.marks, 0.2)
            wait_tool.each(got, who, self.marks)
        a, b = self.paths
        self.assertEqual(said.getvalue(), f"11 · waits · Wait: session 01 reads my results. · {a} · bookmark "
                         f"2026-10-29T17:10:00\nnot started · working · {b}\n")


class MissedTest(unittest.TestCase):
    """Seat 01 waits on 11 for real: the real hear, finish and record reads, on files in a folder of their own."""

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.sessions = os.path.join(self.work.name, "account", "sessions")
        os.makedirs(self.sessions)
        self.spoke = os.path.join(self.work.name, "11.jsonl")
        self.pid = os.getpid()
        for n, path in (("01", os.path.join(self.work.name, "01.jsonl")), ("11", self.spoke)):
            os.makedirs(os.path.join(self.work.name, "work", n))
            with open(os.path.join(self.work.name, "work", n, registry.RECORD), "w") as f:
                json.dump({"number": n, "title": f"{n}-test", "session_id": SID[n], "transcript": path,
                           "pid": self.pid if n == "11" else 0}, f)
            open(path, "w").close()
        for p in (patch.object(registry, "WORK", os.path.join(self.work.name, "work")),
                  patch.object(registry, "LIVE", [os.path.join(self.work.name, "account")]),
                  patch.object(registry, "PUBLISHED", [0.0, None]), patch.object(registry, "READ_FROM", [None]),
                  patch.object(ports, "started", lambda pids, fresh=False: {int(p): "" for p in pids})):
            p.start()
            self.addCleanup(p.stop)
        self.status("busy")
        self.write({"type": "user", "uuid": "u1", "origin": {"kind": "human"},
                    "message": {"role": "user", "content": "Build B5."}},
                   {"type": "assistant", "uuid": "a1", "message": {"role": "assistant", "content": [
                       {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "ls"}}]}})
        successor.take("01", ["11"])
        # The older ask, read and answered half an hour ago, as 45's record kept it.
        old = time.strftime(wait_tool.STAMP, time.localtime(time.time() - 1800))
        follow.update("01", successor.path("01"), lambda d: d["11"].update(
            {"bookmark": old, "asked": old, "move": "ruling: grant lines 1 to 5 of that file.", "work": follow.work("11")}))

    def status(self, status: str) -> None:
        """Claude Code's record of 11, written in place, as Claude Code writes it."""
        with open(os.path.join(self.sessions, f"{self.pid}.json"), "w") as f:
            f.write(json.dumps({"pid": self.pid, "sessionId": SID["11"], "status": status, "startedAt": 0,
                                "statusUpdatedAt": int(time.time() * 1000)}))

    def write(self, *records: dict) -> None:
        """Records added to 11's transcript in one write."""
        with open(self.spoke, "a") as f:
            f.write("".join(json.dumps({"timestamp": utc(time.time()), **d}) + "\n" for d in records))

    def waited(self, then) -> str:
        """What the one wait of seat 01 says, `then` running once it waits,
        and that it ended well before its limit."""
        said, hand, start = io.StringIO(), threading.Timer(1.5, then), time.time()
        hand.start()
        with redirect_stdout(said):
            wait_tool.seat_main("01", SID["01"], 8)
        hand.join()
        self.assertLess(time.time() - start, 6, f"Unheard until the wait's limit: {said.getvalue()}")
        return said.getvalue()

    # Guards: 3 December, session 45's ask of 16:49:02 unheard by session 40's wait until 16:53
    def test_an_ask_closed_under_a_notice_its_session_never_answers_wakes_its_lead(self):
        def ask():
            self.write({"type": "assistant", "uuid": "a2", "message": {"role": "assistant", "content": [
                {"type": "text", "text": "# Search asks: one line needed\n\n**Your move**\n\n"
                                         "Ruling: grant line 7 of that file."}]}})
            time.sleep(0.25)
            notice = "<task-notification>\n<status>completed</status>\n</task-notification>"
            self.write({"type": "system", "subtype": "stop_hook_summary"},
                       {"type": "system", "subtype": "turn_duration", "durationMs": 3874},
                       {"type": "user", "uuid": "u2", "isMeta": True, "turnCompanion": True, "queueTranscriptOnly": True,
                        "message": {"role": "user", "content": "<system-reminder>\n</system-reminder>"}},
                       {"type": "user", "uuid": "u3", "queueTranscriptOnly": True,
                        "origin": {"kind": "task-notification"}, "message": {"role": "user", "content": notice}})
            time.sleep(0.05)
            self.status("idle")
        said = self.waited(ask)
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn("11 · asking · Ruling: grant line 7 of that file.", said)

    def test_a_status_moved_within_a_second_of_the_last_read_wakes_its_lead(self):
        def dialog():
            self.write({"type": "assistant", "uuid": "a2", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "t2", "name": "Bash", "input": {"command": "ls"}}]}})
            time.sleep(0.3)
            self.status("waiting")
        said = self.waited(dialog)
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn("11 · blocked", said)

    def test_a_record_unreadable_as_the_wait_arms_is_still_heard(self):
        read, calls = registry.claude_records, []

        def half(fresh=False):
            calls.append(1)
            return {} if len(calls) == 1 else read(fresh)
        with patch.object(registry, "claude_records", side_effect=half):
            said = self.waited(lambda: self.status("waiting"))
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn("11 · blocked", said)


class OutputTest(unittest.TestCase):
    """wake.output() on a real process: its standard output's path, by F_GETPATH."""

    def output(self, stdout) -> str:
        return subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {LIB!r}); import wake; "
                               "sys.stderr.write(wake.output())"],
                              stdout=stdout, stderr=subprocess.PIPE, text=True, check=True).stderr

    def test_its_output_file_is_named_and_a_pipe_names_none(self):
        with tempfile.NamedTemporaryFile() as f:
            self.assertEqual(self.output(f), os.path.realpath(f.name))
        self.assertEqual(self.output(subprocess.DEVNULL), "/dev/null")
        self.assertEqual(self.output(subprocess.PIPE), "")


if __name__ == "__main__":
    unittest.main()
