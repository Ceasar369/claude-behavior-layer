#!/usr/bin/env python3
"""Check hooks/wave-written.py lets a seat read its own wake past its wave, and refuses every other call."""

import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import time
import unittest
import unittest.mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
SPEC = importlib.util.spec_from_file_location("wave_written", os.path.join(HERE, "wave-written.py"))
HOOK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HOOK)
import wake  # noqa: E402

# A made-up world: seat 26 wrote wave 3 this turn; seats 26 and 20 each keep a wakes.log.
ROOT = tempfile.mkdtemp()
HOOK.registry.number_of = lambda sid, held=None: {"me": "26"}.get(sid)
HOOK.registry.folder = lambda n: os.path.join(ROOT, n)
HOOK.waves.open_wave = lambda nn: (3, {}, [])
MINE = "/private/tmp/claude-501/x/tasks/bmine.output"
THEIRS = "/private/tmp/claude-501/x/tasks/btheirs.output"
for seat, out in (("26", MINE), ("20", THEIRS)):
    os.makedirs(os.path.join(ROOT, seat))
    with open(os.path.join(ROOT, seat, "wakes.log"), "w") as f:
        f.write(f"2026-11-30T19:04:10 armed · seat · 24 since the start · limit 3000 s\n"
                f"2026-11-30T19:04:18 woke on 23 · 23 done · output in {out}\n"
                f"2026-11-30T19:09:59 woke on 28 · 28 done · output in /dev/null\n")
TRANSCRIPT = os.path.join(ROOT, "turn.jsonl")
WOKE = time.time() - 60
with open(TRANSCRIPT, "w") as f:
    for d in ({"type": "user", "message": {"role": "user", "content": "Go on."}},
              {"type": "assistant", "message": {"content": [{
                  "type": "tool_use", "name": "Bash",
                  "input": {"command": "python3 .claude/tools/clarify-page.py wave 26 --items x"}}]}}):
        f.write(json.dumps(d) + "\n")


def call(tool: str, said: dict) -> str:
    """Seat 26's call, as the hook answers it: its refusal, or "" when it passes."""
    event = {"session_id": "me","transcript_path": TRANSCRIPT, "tool_name": tool, "tool_input": said}
    out = io.StringIO()
    with contextlib.redirect_stdout(out), unittest.mock.patch("sys.stdin", io.StringIO(json.dumps(event))):
        try:
            HOOK.main()
        except SystemExit:
            pass
    return out.getvalue()


def bash(command: str) -> str:
    return call("Bash", {"command": command})


class WaveRead(unittest.TestCase):
    # Guards: the seat's own wake, read through a wave it wrote this turn, refused, or the
    # call that passed not the one D3's opened() finds.
    def test_a_wake_file_reads_through_and_is_marked_read(self):
        for command in (f"cat {MINE}", f"head -n 40 {MINE}", f"tail -20 {MINE}",
                        f"grep -n 'done' {MINE}", f"cat {MINE.removeprefix('/private')}"):
            self.assertEqual(bash(command), "", command)
        self.assertEqual(call("Read", {"file_path": MINE}), "")
        print("passed: cat, head, tail, grep and Read on the seat's own wake")

        said = {"file_path": MINE}
        self.assertEqual(call("Read", said), "")
        seen = os.path.join(ROOT, "seen.jsonl")
        with open(seen, "w") as f:
            f.write(json.dumps({"type": "assistant", "timestamp": time.strftime(
                "%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()), "message": {"content": [{
                    "type": "tool_use", "name": "Read", "input": said}]}}) + "\n")
        self.assertTrue(wake.opened(seen, MINE, WOKE))
        print("marked read: the call that passed is the one D3's opened() finds")

    # Guards: a wake read joined to anything else, a file the seat's wakes.log never named,
    # or another seat's wake, read past the wave.
    def test_anything_but_the_seats_own_wake_is_refused(self):
        for command in (f"cat {MINE} && rm -rf code", f"cat {MINE}; ls", f"cat {MINE} | sh",
                        f"cat {MINE} > /tmp/copy", f"cat $(echo {MINE})", f"cat `echo {MINE}`",
                        f"cat {MINE}\nls", f"cat {MINE} &", f"sed -n 1p {MINE}"):
            self.assertIn("Refused: wave 3", bash(command), command)
        print("refused: a wake read joined to anything else")

        other = "/private/tmp/claude-501/x/tasks/bother.output"
        for command in (f"cat {other}", f"cat {MINE} {other}", f"cat {MINE} notes.txt",
                        f"grep -f /etc/passwd {MINE}", "cat /dev/null", "cat"):
            self.assertIn("Refused: wave 3", bash(command), command)
        self.assertIn("Refused: wave 3", call("Read", {"file_path": other}))
        self.assertIn("Refused: wave 3", call("Read", {"file_path": "/dev/null"}))
        print("refused: a file the seat's wakes.log never named")

        self.assertIn("Refused: wave 3", bash(f"cat {THEIRS}"))
        self.assertIn("Refused: wave 3", call("Read", {"file_path": THEIRS}))
        print("refused: seat 20's wake, read by seat 26")

    # Guards: three sessions left waiting on their driver's yes while its wave waited on me.
    def test_one_line_to_a_driven_session_passes_and_nothing_beside_it(self):
        import successor
        say = "python3 .claude/tools/panes.py say --to {} --line '{}'"
        with unittest.mock.patch.object(successor, "taken", lambda mm: {"07": {}} if mm == "26" else {}):
            for line in ("Your points are right: start.", "Read `a.md`; it'\\''s yours."):
                self.assertEqual(bash(say.format("07", line)), "", line)
            for command in (say.format("08", "Go."), say.format("07", "Go.") + "; rm -rf code",
                            say.format("07", "Go.") + " && ls", 'python3 .claude/tools/panes.py say --to 07 --line "$(ls)"',
                            'python3 .claude/tools/panes.py say --to 07 --line "`ls`"',
                            "python3 .claude/tools/panes.py close 07"):
                self.assertIn("Refused: wave 3", bash(command), command)


if __name__ == "__main__":
    unittest.main()
