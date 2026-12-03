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
import time
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(os.path.dirname(HERE), "lib")
sys.path.insert(0, LIB)
import drive  # noqa: E402
import finish  # noqa: E402
import follow  # noqa: E402
import hear  # noqa: E402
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
