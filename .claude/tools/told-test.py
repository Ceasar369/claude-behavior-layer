#!/usr/bin/env python3
"""Check that a closed turn tells its finish by its last line, whatever the session left running, on made-up transcripts, never a real seat."""

import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import finish  # noqa: E402
import registry  # noqa: E402

# 23 November 2026, 15:11:23 on the Mac that ran it: the second session 22
# reported its proof run done, its two servers still up.
REPORTED = "2026-11-23T20:11:23.655Z"
REPORT = ("# B2 proof run: nine pass\n\nAll nine checks passed.\n\n**Running**\n\n"
          "- Band 22's servers stay up on 3000 and 4000.\n\n**Your move**\n\n"
          "Wait: session 20, my team's lead, checks B2. Its report: `.claude/state/sessions/22/report.md`.")
# The two commands as session 22 typed them: an env file names each port,
# so neither says PORT=, nor pnpm dev.
SERVERS = (("node --env-file=/tmp/s22/a.env src/server.ts > /tmp/s22/a.log 2>&1", "b2spc4yzr"),
           ("node --env-file=/tmp/s22/b.env src/server.ts > /tmp/s22/b.log 2>&1", "b7vhwtuaf"))


def prompt(at: str) -> dict:
    return {"type": "user", "uuid": "u0", "parentUuid": None, "timestamp": at,
            "message": {"role": "user", "content": "Read your mission file whole, then do what it says."}}


def says(text: str, at: str, uid: str, parent: str) -> dict:
    return {"type": "assistant", "uuid": uid, "parentUuid": parent, "timestamp": at,
            "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}


def server(k: int, at: str, parent: str) -> list:
    """One server sent to the background: its call, then Claude Code's answer naming its task."""
    command, task = SERVERS[k]
    call = {"type": "assistant", "uuid": f"c{k}", "parentUuid": parent, "timestamp": at, "message": {
        "role": "assistant", "content": [{"type": "tool_use", "id": f"toolu_{k}", "name": "Bash", "input": {
            "command": command, "description": "Start one of band 22's servers", "run_in_background": True}}]}}
    answer = {"type": "user", "uuid": f"r{k}", "parentUuid": f"c{k}", "timestamp": at,
              "toolUseResult": {"stdout": "", "stderr": "", "backgroundTaskId": task},
              "message": {"role": "user", "content": [{"tool_use_id": f"toolu_{k}", "type": "tool_result",
                                                       "content": f"Command running in background with ID: {task}."}]}}
    return [call, answer]


def closed(at: str, parent: str) -> list:
    """Claude Code's two records at a turn's stop moment: its stop hooks let it end, then its end."""
    return [{"type": "system", "subtype": "stop_hook_summary", "hookCount": 9, "preventedContinuation": False,
             "uuid": "h1", "parentUuid": parent, "timestamp": at},
            {"type": "system", "subtype": "turn_duration", "durationMs": 57433, "uuid": "t1", "parentUuid": "h1",
             "timestamp": at}]


def proof_run(last: list) -> list:
    """Session 22's turn as it ran: both servers up from 14:45, then `last`."""
    return [prompt("2026-11-23T19:40:33.000Z"), *server(0, "2026-11-23T19:45:58.896Z", "u0"),
            *server(1, "2026-11-23T19:45:59.006Z", "r0"), *last]


class Made(unittest.TestCase):
    """A made-up transcript, in a folder of its own, gone after its test."""

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)

    def transcript(self, records: list) -> str:
        path = os.path.join(self.folder.name, f"{self.id().rsplit('.', 1)[-1]}.jsonl")
        with open(path, "w") as f:
            f.write("".join(json.dumps(d) + "\n" for d in records))
        return path


class Read(Made):
    """lib/finish.py's read(), as a wait asks it, for a session sitting at
    its prompt with both servers still up."""

    SID = "aaaaaaaa-0000-0000-0000-000000000022"

    def finish(self, last: str) -> dict:
        path = self.transcript(proof_run([says(last, REPORTED, "a9", "r1"), *closed(REPORTED, "a9")]))
        held = {"22": {"session_id": self.SID, "transcript": path, "title": "22-proof-run"}}
        claude = {self.SID: {"status": "shell", "startedAt": 1795462825000, "pid": 1}}
        with patch.object(registry, "entries", lambda: held), \
                patch.object(registry, "claude_records", lambda fresh=False: claude):
            return finish.read("22", "")

    # Guards: the 23 November report hidden by two running servers, its lead never woken
    def test_a_report_under_two_running_servers_wakes_its_lead(self):
        got = self.finish(REPORT)
        self.assertEqual(got["kind"], "done")
        self.assertTrue(finish.new(got, ""))


if __name__ == "__main__":
    unittest.main()
