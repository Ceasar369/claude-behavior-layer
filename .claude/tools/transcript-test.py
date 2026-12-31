#!/usr/bin/env python3
"""Check that the one wait never loses a finish its seat never read, on seats in a folder of their own, never a real seat."""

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
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(os.path.dirname(HERE), "lib")
sys.path.insert(0, LIB)
import drive  # noqa: E402
import finish  # noqa: E402
import follow  # noqa: E402
import hear  # noqa: E402
import ports  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402
import transcripts  # noqa: E402
import typist  # noqa: E402
import wake  # noqa: E402
import waves  # noqa: E402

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


def fresh(test: unittest.TestCase) -> None:
    """A new made-up world for TEST, as its setUp builds it."""
    test.doCleanups()
    test.setUp()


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
        """The one wait of seat 01, each finish read off `kinds`, its output sent to self.out."""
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


class WorkingTest(Seat):
    # Guards: a session asked a Ruling to push while I decided pushing with another, and one drafted words
    # for a session while I worked with it.
    def test_a_session_i_typed_in_lately_is_held_and_a_typed_line_never_counts(self):
        now = time.mktime((2026, 12, 9, 15, 0, 0, 0, 0, -1))
        at = lambda minutes: time.strftime(transcripts.STAMP, time.localtime(now - minutes * 60))
        said = {"11": [("User", "", ["remain idle, I deal with pushing here"], at(10)),
                       ("Session 11", "", ["Holding."], at(9))],
                "12": [("User", "", ["Session 03, my driver, reports E2 done."], at(5)),
                       ("User", "", ["an old word of mine"], at(120))]}
        kept = {"12": [{"at": at(6), "by": "03", "line": typist.digest("Session 03, my driver, reports E2 done.")}]}
        with patch.object(registry, "claude_records", return_value={SID["11"]: {}, SID["12"]: {}}), \
                patch.object(transcripts, "turns", side_effect=lambda path, n: said[n]), \
                patch.object(typist, "into", side_effect=lambda n: [dict(e) for e in kept.get(n, [])]), \
                patch.object(os.path, "isfile", return_value=True):
            self.assertEqual(typist.working("01", now),
                             [("11", "11-test", "remain idle, I deal with pushing here")])
            self.assertEqual(typist.working("11", now), [])


class UnreadTest(Seat):
    # Guards: a seat's stray wait woke on a done, nobody read it, and the next arm lost it.
    def test_a_finish_is_told_again_until_its_wake_is_read(self):
        successor.take("01", ["11"])
        self.assertTrue(self.run_wait({"11": "done"}).startswith("Woke on 11."))
        # The seat named the file only before the wake: that read an older wake.
        self.seat_calls((-60, f"head -3 {OUT}"), (5, "python3 .claude/tools/transcript.py wait --awake"))
        said = self.run_wait({"11": "done"})
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn(f"11 · done · {TOLD}", said)
        self.assertIn(f"unread · 11 told in {OUT}", self.log())
        # The seat named it without /private, as Claude Code's own line names it: read, it never wakes twice.
        self.seat_calls((5, f"head -3 {SHORT}; grep -n State: {SHORT}"))
        said = self.run_wait({"11": "done"})
        self.assertTrue(said.startswith("Woke at its limit"), said)
        self.assertEqual(successor.taken("01")["11"]["bookmark"], "2026-10-29T17:10:00")
        self.assertTrue(self.run_wait({"11": "done"}).startswith("Woke at its limit"))
        # Output sent nowhere is never read; naming /dev/null for another command reads nothing.
        fresh(self)
        self.out = "/dev/null"
        successor.take("01", ["11"])
        self.assertTrue(self.run_wait({"11": "done"}).startswith("Woke on 11."))
        self.seat_calls((5, "ls nothing 2>/dev/null; cat /dev/null"))
        said = self.run_wait({"11": "done"})
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn(TOLD, said)
        # One finish told again goes to a second file, the one the seat then reads: never a third wake.
        fresh(self)
        successor.take("01", ["11"])
        self.run_wait({"11": "done"})
        self.out = OUT.replace("b1wait", "b2wait")
        self.assertIn(TOLD, self.run_wait({"11": "done"}))
        self.seat_calls((5, f"cat {self.out}"))
        self.out = OUT.replace("b1wait", "b3wait")
        self.assertTrue(self.run_wait({"11": "done"}).startswith("Woke at its limit"))
        # Several sessions in one wake follow that wake's read.
        fresh(self)
        successor.take("01", ["11", "12"])
        self.assertTrue(self.run_wait({"11": "done", "12": "done"}).startswith("Woke on 11, 12."))
        said = self.run_wait({"11": "done", "12": "done"})
        self.assertTrue(said.startswith("Woke on 11, 12."), said)
        self.assertIn(f"11 · done · {TOLD}", said)
        self.assertIn(f"12 · done · {TOLD}", said)
        self.seat_calls((5, f"head {OUT}"))
        self.assertTrue(self.run_wait({"11": "done", "12": "done"}).startswith("Woke at its limit"))


class SelfArmedTest(Seat):
    """The wait hooks/unwatched.py arms: its exit 2 wakes its seat."""

    def armed(self, kinds: dict, dead=None) -> tuple:
        """What one self-armed wait exits on, and says to its seat."""
        said = io.StringIO()
        self.addCleanup(setattr, wake, "TO", "")
        read = lambda n, mark="": finish.found(kinds.get(n, "working"), "2026-10-29T17:10:00", move="Wait: you move next.")
        with patch.object(finish, "read", side_effect=read), patch.object(wait_tool, "LONGEST", 0), \
                patch.object(wait_tool, "unwakeable", side_effect=lambda *a: dead or {}), \
                patch.object(hear, "until", side_effect=lambda check, *a, **k: check()), redirect_stderr(said):
            return wait_tool.self_armed("01", SID["01"], 0), said.getvalue()

    # Guards: a driver asleep on its team's finish, since it forgot to arm its wait again.
    def test_a_finish_wakes_the_seat_and_names_the_file_to_read(self):
        path = os.path.join(registry.folder("01"), wait_tool.WOKE)
        self.assertEqual(self.armed({}), (0, ""))  # nothing driven: no wake
        successor.take("01", ["11"])
        code, said = self.armed({"11": "done"})
        self.assertEqual(code, 2)
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn(wait_tool.WOKE, said)
        with open(path) as f:
            self.assertIn("State: done", f.read())
        # Never read, it is told again; read, its bookmark moves.
        code, said = self.armed({"11": "done"})
        self.assertIn(TOLD, said)
        # Guards: one ask woke its seat four times in ten seconds: it answered each from the wake's own words.
        at = lambda s: {"type": "queue-operation", "timestamp": utc(time.time() + s)}
        waiting = {**at(5), "operation": "enqueue", "content": said}
        reached = {"type": "attachment", "timestamp": utc(time.time() + 5),
                   "attachment": {"type": "queued_command", "prompt": f"<task-notification>\n{said}"}}
        # Bug: a finish told twice, its first wake still in line as its seat's turn ended. One dropped from the line
        # reached nobody, and is told again.
        for records, again in (([waiting], False), ([waiting, {**at(-60), "operation": "remove"}], True), ([reached], False)):
            with open(self.held["01"]["transcript"], "w") as f:
                f.write("".join(json.dumps(d) + "\n" for d in records))
            self.assertEqual("Woke on 11" in self.armed({"11": "done"})[1], again, records)
        fresh(self)
        successor.take("01", ["11"])
        self.armed({"11": "done"})
        self.seat_calls((5, f"cat {os.path.join(registry.folder('01'), wait_tool.WOKE)}"))
        self.assertNotIn("Woke on 11", self.armed({"11": "done"})[1])
        # A paused drive hears nothing.
        with patch.object(drive, "state", return_value="paused"):
            self.assertEqual(self.armed({"11": "asking"}), (0, ""))

    # Guards: a seat woken each time its turn ends, by sessions that wait on it and say nothing new.
    def test_what_nothing_can_wake_is_told_once(self):
        successor.take("01", ["11"])
        dead = {"11": {"kind": "waits", "at": "2026-10-29T17:05:00", "move": "Wait: you move next."}}
        code, said = self.armed({}, dead)
        self.assertEqual((code, said.startswith("Nothing can wake this wait.")), (2, True), said)
        self.assertTrue(self.armed({}, dead)[1].startswith("Woke at its limit"))
        # Its move changed: told again.
        dead["11"] = {**dead["11"], "move": "Wait: session 01 answers."}
        self.assertTrue(self.armed({}, dead)[1].startswith("Nothing can wake this wait."))

    # Guards: an orphan holding its seat's one wait, so its successor's never starts.
    def test_it_ends_with_the_claude_process_above_it(self):
        child = (f"import importlib.util, os, sys, time; sys.path.insert(0, {LIB!r}); "
                 f"s = importlib.util.spec_from_file_location('t', {os.path.join(HERE, 'transcript.py')!r}); "
                 "t = importlib.util.module_from_spec(s); s.loader.exec_module(t); t.PULSE = 0.1; "
                 "t.outlives(os.getppid()); print(os.getpid(), flush=True); time.sleep(30)")
        above = subprocess.Popen([sys.executable, "-c", f"import subprocess, sys; subprocess.run([sys.executable, '-c', {child!r}])"],
                                 stdout=subprocess.PIPE, text=True)
        pid = int(above.stdout.readline())
        above.kill()
        above.wait()
        self.assertTrue(ports.gone([pid], 5))
        above.stdout.close()


class HandingOverTest(Seat):
    # Guards: a driver woken by the report its own handover asks for.
    def test_a_seat_writing_its_handovers_report_wakes_nobody(self):
        import handover
        successor.take("01", ["11"])
        with patch.object(handover, "progress", return_value={"step": "saving", "by": "01"}):
            self.assertTrue(self.run_wait({"11": "done"}).startswith("Woke at its limit"))
        # A handover that failed leaves its finish to its driver.
        with patch.object(handover, "progress", return_value={"step": "failed", "by": "01"}):
            self.assertTrue(self.run_wait({"11": "done"}).startswith("Woke on 11."))


class AsTodayTest(Seat):
    def test_a_stopped_reused_or_gone_session_or_no_path_found_reads_as_today(self):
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
        # A gone session wakes once.
        fresh(self)
        successor.take("01", ["11"])
        with patch.object(wait_tool, "GRACE", 0):
            said = self.run_wait({"11": "gone"})
            self.assertTrue(said.startswith("Woke on 11."), said)
            said = self.run_wait({"11": "gone"})
        self.assertTrue(said.startswith("Woke at its limit"), said)
        self.assertNotIn(TOLD, said)
        # No path found: as today, and it says so.
        fresh(self)
        self.out = ""
        successor.take("01", ["11"])
        self.assertTrue(self.run_wait({"11": "done"}).startswith("Woke on 11."))
        self.assertTrue(self.run_wait({"11": "done"}).startswith("Woke at its limit"))
        self.assertIn("output · no path found, read as today", self.log())


class DeadTest(Seat):
    """Seat 01 drives 11 and 12; each finish is read as finish reads it, by its bookmark."""

    # A session's turn ended on this. Its lead read it, then armed its wait on it. Nothing could wake it.
    AT, MOVE = "2026-12-10T19:05:12", "Wait: you move next.\nI stay idle."

    def wait(self, last: dict, settled: dict | None = None) -> str:
        """The one wait of seat 01, each session's last finish (kind, at, move) counted after its bookmark alone."""
        # `settled` replaces them once SETTLE passed. Each bookmark sits on its session's finish.
        def read(n, mark=""):
            kind, at, move = last[n]
            if kind == "working" or kind in wait_tool.MOVED and at <= mark:
                return finish.found("working" if kind == "working" else "idle")
            return finish.found(kind, at, move=move)
        successor.take("01", list(last))
        follow.update("01", successor.path("01"), lambda d: [d[n].update({"bookmark": self.AT}) for n in last])
        said = io.StringIO()
        with patch.object(finish, "read", side_effect=read), \
                patch.object(hear, "until", side_effect=lambda check, *a, **k: check()), \
                patch.object(time, "sleep", side_effect=lambda s: last.update(settled or {})), \
                patch.object(wake, "output", create=True, side_effect=lambda: self.out), redirect_stdout(said):
            wait_tool.seat_main("01", SID["01"], 0)
        return said.getvalue()

    # Guards: a wait on a session idle since its turn ended could never end.
    def test_a_wait_on_a_session_whose_read_turn_ended_ends_at_once(self):
        said = self.wait({"11": ("waits", self.AT, self.MOVE)})
        self.assertEqual(said, "Nothing can wake this wait.\n\n11 · waits since 19:05 · Wait: you move next. I stay idle.\n")
        self.assertIn("nothing can wake this wait · 11 · waits since 19:05 · Wait: you move next. I stay idle.", self.log())
        # The wait naming its sessions ends the same.
        successor.take("01", ["11", "12"])
        with patch.object(wait_tool, "SETTLE", 0), patch.object(finish, "read", side_effect=lambda n, mark="": finish.found(
                "done", self.AT, move="Action: stop this session.") if not mark else finish.found("idle")):
            self.assertEqual(wait_tool.wait(["11", "12"], dict.fromkeys(["11", "12"], self.AT), 0, "01")[2],
                             dict.fromkeys(["11", "12"], finish.found("done", self.AT, move="Action: stop this session.")))

    # Guards: a follower's wait quit while I still held the session's open wave, so it never heard the next one.
    def test_a_followers_wait_outlives_its_idle_session(self):
        follow.take("01", "11", "its waves", "I stop it", on_waves=True)
        follow.update("01", follow.path("01"), lambda d: d["11"].update({"bookmark": self.AT}))
        out = io.StringIO()

        def idle(n, mark=""):
            return finish.found("idle") if mark else finish.found("waits", self.AT, move=self.MOVE)
        with patch.object(wait_tool, "SETTLE", 0), patch.object(finish, "read", side_effect=idle), \
                patch.object(hear, "until", side_effect=lambda check, *a, **k: check()), redirect_stdout(out):
            wait_tool.seat_main("01", SID["01"], 0)
            self.assertEqual(wait_tool.wait(["11"], {"11": self.AT}, 0, "01")[2], {})
        self.assertTrue(out.getvalue().startswith("Woke at its limit"), out.getvalue())

    def test_a_wait_on_a_session_that_works_asks_or_starts_its_turn_runs(self):
        for other in (("working", "", ""), ("asking", self.AT, "Ruling: keep it."), ("capped", self.AT, "")):
            fresh(self)
            said = self.wait({"11": ("waits", self.AT, self.MOVE), "12": other})
            self.assertTrue(said.startswith("Woke at its limit"), f"{other[0]}: {said}")
        # A line typed into it as the wait settles starts its turn.
        fresh(self)
        said = self.wait({"11": ("waits", self.AT, self.MOVE)}, {"11": ("working", "", "")})
        self.assertTrue(said.startswith("Woke at its limit"), said)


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

    def test_the_last_finish_wakes_once_and_a_helper_that_cannot_go_on_at_once(self):
        # One finish of two wakes nobody; a capped helper is waited for.
        self.assertIsNone(self.waits({"11": "waits"}))
        self.assertIsNone(self.waits({"11": "waits", "12": "capped"}))
        for kinds in ({"11": "waits", "12": "asking"}, {"11": "done", "12": "stopped"}):
            self.assertEqual(self.waits(kinds), kinds)
        for kind in ("blocked", "gone", "full", "error"):
            self.assertEqual(self.waits({"11": kind}), {"11": kind, "12": "working"}, kind)
        # A finish already read is not counted again.
        self.marks[self.paths[0]] = "2026-10-29T17:10:00"
        self.assertIsNone(self.waits({"11": "waits", "12": "waits"}))

    def test_a_helper_launched_after_the_wait_began_is_heard_and_its_words_name_each_helper(self):
        os.remove(self.paths[1])
        self.assertIsNone(self.waits({"11": "waits", "12": "waits"}))
        late = threading.Timer(0.3, self.names, ("11", "12"))
        late.start()
        self.addCleanup(late.join)
        with self.read({"11": "waits", "12": "waits"}):
            got, who, timed_out = wait_tool.wait_all(self.paths, self.marks, 10)
        self.assertEqual((sorted(who.values()), timed_out), (["11", "12"], False))
        # Its words name each helper, and carry no turn.
        late.join()
        self.marks = dict.fromkeys(self.paths, "")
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
        """What the one wait of seat 01 says, `then` running once it waits, ending well before its limit."""
        said, hand, start = io.StringIO(), threading.Timer(1.5, then), time.time()
        hand.start()
        with redirect_stdout(said):
            wait_tool.seat_main("01", SID["01"], 8)
        hand.join()
        self.assertLess(time.time() - start, 6, f"Unheard until the wait's limit: {said.getvalue()}")
        return said.getvalue()

    # Guards: a session's ask unheard by its lead's wait until minutes later
    def test_an_ask_or_a_status_moved_wakes_its_lead_before_the_limit(self):
        # An ask closed under a notice its session never answers.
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
        # Guards: a lead re-armed its wait over an ask it left open, and stalled five minutes.
        # Its wave holding an item with neither my answer nor the lead's verdict wakes it again, at once.
        os.makedirs(os.path.join(registry.folder("11"), "waves"), exist_ok=True)
        wave = os.path.join(registry.folder("11"), "waves", "wave-1.md")
        with open(wave, "w") as f:
            f.write("# Wave 1\nsent:\n\n## 1 · Use port 1104\nquestion: Which port?\n")
        said = self.waited(lambda: None)
        self.assertTrue(said.startswith("Woke on 11."), said)
        with open(wave, "a") as f:
            f.write("proposed: agree\n  by: 01\n")
        self.assertEqual(waves.unvoiced("11", "01"), [])
        os.remove(wave)
        # A status moved within a second of the last read.
        fresh(self)

        def dialog():
            self.write({"type": "assistant", "uuid": "a2", "message": {"role": "assistant", "content": [
                {"type": "tool_use", "id": "t2", "name": "Bash", "input": {"command": "ls"}}]}})
            time.sleep(0.3)
            self.status("waiting")
        said = self.waited(dialog)
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn("11 · blocked", said)
        # A record unreadable as the wait arms is still heard.
        fresh(self)
        read, calls = registry.claude_records, []

        def half(fresh=False):
            calls.append(1)
            return {} if len(calls) == 1 else read(fresh)
        with patch.object(registry, "claude_records", side_effect=half):
            said = self.waited(lambda: self.status("waiting"))
        self.assertTrue(said.startswith("Woke on 11."), said)
        self.assertIn("11 · blocked", said)


class TypedIntoTest(MissedTest):
    """Seat 01 waits on 11 for real, 01's own line typed into 11 since its bookmark, as a driver's answer is."""

    test_an_ask_or_a_status_moved_wakes_its_lead_before_the_limit = None

    def setUp(self):
        super().setUp()
        for p in (patch.object(typist, "path", lambda nn: os.path.join(self.work.name, f"typed-{nn}.jsonl")),
                  patch.object(wait_tool, "GRACE", 0.5)):
            p.start()
            self.addCleanup(p.stop)
        with open(typist.path("11"), "w") as f:
            f.write(json.dumps({"at": time.strftime(transcripts.STAMP, time.localtime(time.time() - 60)), "by": "01",
                                "line": typist.digest("Go on.")}) + "\n")
        self.write({"type": "user", "uuid": "u9", "origin": {"kind": "human"},
                    "message": {"role": "user", "content": "Go on."}},
                   *({"type": "assistant", "uuid": f"w{i}", "message": {"role": "assistant", "content": [
                       {"type": "tool_use", "id": f"w{i}", "name": "Bash", "input": {"command": "ls"}}]}}
                     for i in range(2000)))

    def ends(self, words: str) -> None:
        """11's turn ends on these words."""
        self.write({"type": "assistant", "uuid": "a2", "message": {"role": "assistant", "content": [
            {"type": "text", "text": f"# Built\n\n**Your move**\n\n{words}"}]}},
                   {"type": "system", "subtype": "turn_duration", "durationMs": 3874})
        self.status("idle")

    def fails(self, error: str, words: str) -> None:
        """11's turn ends on an API error."""
        self.write({"type": "assistant", "uuid": "a2", "isApiErrorMessage": True, "error": error,
                    "message": {"role": "assistant", "content": [{"type": "text", "text": words}]}},
                   {"type": "system", "subtype": "turn_duration", "durationMs": 9})
        self.status("idle")

    def i_type(self) -> None:
        """A line of mine reaches 11, its typing kept by no program."""
        self.write({"type": "user", "uuid": "u10", "origin": {"kind": "human"},
                    "message": {"role": "user", "content": "Leave this one to me, I look at it now."}})

    # Guards: a wait that reads only what is new missing a finish it woke on when it read each conversation whole.
    def test_each_finish_wakes_its_driver(self):
        for state, then in (
                ("done", lambda: self.ends("Action: stop this session. Type `/9-stop`.")),
                ("asking", lambda: self.ends("Ruling: grant line 7 of that file.")),
                ("waits", lambda: self.ends("Wait: session 01 reads my results.")),
                ("blocked", lambda: self.status("waiting")),
                ("error", lambda: self.fails("server_error", "API Error: 529 overloaded")),
                ("capped", lambda: self.fails("rate_limit", "You've hit your limit")),
                ("full", lambda: self.fails("invalid_request", "Prompt is too long")),
                ("gone", lambda: os.remove(os.path.join(self.sessions, f"{self.pid}.json"))),
                ("stopped", lambda: os.remove(os.path.join(registry.folder("11"), registry.RECORD))),
                ("yours", self.i_type)):
            with self.subTest(state):
                fresh(self)
                said = self.waited(then)
                self.assertTrue(said.startswith("Woke on 11."), said)
                self.assertIn(f"11 · {state}", said)

    # Guards: session 10's wait on half a core for an afternoon, each of eight conversations read whole at each change of one.
    def test_a_change_reads_what_is_new_alone(self):
        loads, read = [], json.loads

        def works():
            for i in range(10):
                self.write({"type": "assistant", "uuid": f"n{i}", "message": {"role": "assistant", "content": [
                    {"type": "tool_use", "id": f"n{i}", "name": "Bash", "input": {"command": "ls"}}]}})
                time.sleep(0.05)
            self.ends("Ruling: grant line 7 of that file.")
        with patch.object(json, "loads", side_effect=lambda *a, **k: loads.append(1) or read(*a, **k)):
            self.waited(works)
        # Its 2,000 records are read whole once by each of its two readers, and once more to say what woke it.
        self.assertLess(len(loads), 4 * 2000)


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
