#!/usr/bin/env python3
"""Check panes.py say types a line once, names a busy reader as typed, keeps an advised team's lead for its advisor, and
that a typed line reaches a session behind a running call."""

import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import panes  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import sendnow  # noqa: E402
import successor  # noqa: E402

SPEC = importlib.util.spec_from_file_location("panes_tool_test", os.path.join(HERE, "panes.py"))
TOOL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(TOOL)

SID = {n: f"aaaaaaaa-0000-0000-0000-0000000000{n}" for n in ("05", "07", "13", "20", "21", "30")}
TITLES = {"05": "05-advisor", "07": "07-docs", "13": "13-driver", "20": "20-lead", "21": "21-launched", "30": "30-other"}


class Say(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.held = {n: {"number": n, "title": TITLES[n], "session_id": SID[n], "transcript": ""} for n in SID}
        self.held["21"]["by"] = "20"
        self.status = {n: "idle" for n in SID}
        self.typed = []
        for p in (patch.object(registry, "WORK", self.work.name), patch.object(registry, "ROOT", self.work.name),
                  patch.object(registry, "entries", side_effect=lambda: self.held),
                  patch.object(registry, "claude_records", side_effect=lambda fresh=False: {
                      SID[n]: {"status": self.status[n], "pid": 100 + int(n)} for n in SID}),
                  patch.object(panes, "pane", side_effect=lambda mine, pid, fresh: f"P{mine['number']}"),
                  patch.object(panes, "anchor", side_effect=lambda to: f"P{int(to):02d}"),
                  patch.object(panes, "ids", return_value={f"P{n}" for n in SID}),
                  patch.object(panes, "say", side_effect=lambda at, line, enter=True: self.typed.append((at, line))
                               or True),
                  patch.object(plans, "plan", side_effect=lambda nn: {"stages": [{"missions": []}]}
                               if nn == "20" else {"stages": []}),
                  patch.object(TOOL.time, "sleep")):
            p.start()
            self.addCleanup(p.stop)

    def say(self, to: str, line: str, by: str = "") -> tuple:
        """`panes.py say --to TO --line LINE`, run by session BY: (stdout, stderr, exit code)."""
        out, err, code = io.StringIO(), io.StringIO(), 0
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_SESSION_ID"}
        env.update({"CLAUDE_CODE_SESSION_ID": SID[by]} if by else {})
        with patch.object(sys, "argv", ["panes.py", "say", "--to", to, "--line", line]), \
                patch.dict(os.environ, env, clear=True), redirect_stdout(out), redirect_stderr(err):
            try:
                TOOL.main()
            except SystemExit as e:
                # sys.exit("…") exits 1, its sentence on stderr.
                code, said = (e.code, "") if isinstance(e.code, int) or e.code is None else (1, e.code)
                err.write(said)
        return out.getvalue(), err.getvalue(), code or 0

    def advise(self, *numbers):
        """Advisor 05's list holds NUMBERS, each as itself."""
        os.makedirs(registry.folder("05"), exist_ok=True)
        with open(os.path.join(registry.folder("05"), "advising.json"), "w") as f:
            json.dump({n: {"title": TITLES[n], "session": SID[n]} for n in numbers}, f)


class BusyTest(Say):
    # Guards: Wave 9, item 34: a busy reader's note read as nothing typed, and each line sent three times.
    def test_a_line_into_a_busy_pane_types_once_and_reads_typed(self):
        self.status["07"] = "busy"
        out, err, code = self.say("7", "Go on with your mission.")
        self.assertEqual(self.typed, [("P07", "Go on with your mission.")])
        self.assertEqual(code, 0)
        self.assertEqual(out, "P07\n")
        self.assertTrue(err.startswith("Typed: session 07 is working"), err)
        self.assertIn("Never type it again", err)

    def test_a_line_into_an_idle_pane_says_its_pane_alone(self):
        out, err, code = self.say("7", "Go on.")
        self.assertEqual((out, err, code), ("P07\n", "", 0))
        self.assertEqual(len(self.typed), 1)


class AdvisedTest(Say):
    # Guards: Wave 11, item 37: an advised team's lead hears through its advisor alone.
    def test_another_session_typing_into_an_advised_lead_is_refused(self):
        self.advise("20")
        out, err, code = self.say("20", "Launch stage B.", by="30")
        self.assertEqual((out, code, self.typed), ("", 1, []))
        self.assertIn("Refused", err)
        self.assertIn("session 05", err)
        self.assertIn("Nothing was typed", err)

    def test_its_advisor_types_into_it(self):
        self.advise("20")
        self.assertEqual(self.say("20", "Launch stage B.", by="05")[2], 0)
        self.assertEqual(len(self.typed), 1)

    def test_its_drive_chain_types_into_it(self):
        self.advise("20")
        successor.take("13", ["20"])
        self.assertEqual(self.say("20", "Go on with stage B.", by="13")[2], 0)
        self.assertEqual(self.say("20", "Session 21 reports: its work is done.", by="21")[2], 0)
        self.assertEqual(len(self.typed), 2)

    # Guards: 3 December, wave 9 item 28: a lead's thinker refused its answer, so each one climbed the driver.
    def test_its_drives_thinker_types_into_it(self):
        self.advise("20")
        for nn, got in (("20", {"by": "13"}), ("13", {"thinker": "07"})):
            os.makedirs(os.path.join(registry.folder(nn), "autonomous-drive"))
            with open(os.path.join(registry.folder(nn), "autonomous-drive", "drive.json"), "w") as f:
                json.dump(got, f)
        self.assertEqual(self.say("20", "Session 07, my thinker, answers that the trial is 3 days.", by="07")[2], 0)
        self.assertEqual(len(self.typed), 1)
        self.assertEqual(self.say("20", "Launch stage B.", by="30")[2], 1)
        self.assertEqual(len(self.typed), 1)

    def test_a_lead_types_into_its_thinkers_pane(self):
        self.advise("20", "07")
        self.assertEqual(self.say("07", "Session 20, my team's lead, asks what no rule settles.", by="20")[2], 0)

    def test_a_lead_no_advisor_lists_takes_any_line(self):
        self.advise("07")
        self.assertEqual(self.say("20", "Launch stage B.", by="30")[2], 0)

    def test_a_line_from_outside_any_session_is_typed(self):
        self.advise("20")
        self.assertEqual(self.say("20", "Launch stage B.")[2], 0)


class SendNowTest(Say):
    """Session 07 works, its conversation holding the calls and the queue each test writes."""

    LINE = "Session 13, my driver, reports that the trial is three days."

    def setUp(self):
        super().setUp()
        self.held["07"].update(pane="P07", transcript=os.path.join(self.work.name, "07.jsonl"))
        self.status["07"] = "busy"
        self.pressed = []
        for p in (patch.object(panes, "press", side_effect=lambda at, *keys: self.pressed.append((at, keys)) or True),
                  patch.object(sendnow, "NOW", 0)):
            p.start()
            self.addCleanup(p.stop)

    def talk(self, *records):
        with open(self.held["07"]["transcript"], "w") as f:
            f.write("".join(json.dumps(r) + "\n" for r in records))

    def call(self, name, i="t1"):
        return {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": i, "name": name, "input": {}}]}}

    def ends(self, i="t1"):
        return {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": i, "content": "ok"}]}}

    def queue(self, operation="enqueue", content=None):
        return {"type": "queue-operation", "operation": operation, "content": content or self.LINE}

    def later(self, line=None):
        if run := sendnow.after("P07", line or self.LINE):
            run.join()
        return self.pressed

    # Guards: 3 December, 12:46: my words to session 32 waited behind its own foreground wait until I pressed Escape.
    def test_a_line_queued_behind_a_running_command_is_sent_now(self):
        self.talk(self.call("Bash"), self.queue())
        self.assertEqual(self.later(), [("P07", ("send-now",))])

    def test_a_subagent_beside_it_moves_too(self):
        self.talk(self.call("Bash"), self.call("Agent", "t2"), self.queue())
        self.assertEqual(len(self.later()), 1)

    def test_a_session_writing_only_words_is_never_cut(self):
        self.talk(self.call("Bash"), self.ends(), self.queue())
        self.assertEqual(self.later(), [])

    def test_a_line_already_read_is_never_pressed(self):
        self.talk(self.call("Bash"), self.queue(), self.queue("remove"))
        self.assertEqual(self.later(), [])
        self.talk(self.call("Bash"), self.queue(), {"type": "queue-operation", "operation": "dequeue"})
        self.assertEqual(self.later(), [])

    def test_a_browser_call_is_never_pressed(self):
        self.talk(self.call("Bash"), self.call("mcp__playwright__browser_click", "t2"), self.queue())
        self.assertEqual(self.later(), [])

    def test_another_line_queued_is_not_this_one(self):
        self.talk(self.call("Bash"), self.queue(content="Other words."))
        self.assertEqual(self.later(), [])

    def test_a_command_waits_for_the_turn_and_an_idle_session_takes_the_line(self):
        self.talk(self.call("Bash"), self.queue(content="/session-report"))
        self.assertEqual(self.later("/session-report"), [])
        self.status["07"] = "idle"
        self.talk(self.call("Bash"), self.queue())
        self.assertEqual(self.later(), [])


class CeilingTest(unittest.TestCase):
    # Guards: 3 December, 02:07: session 31's hung check held it 10 minutes; no call holds a session past 60 seconds.
    def test_no_foreground_call_holds_a_session_past_60_seconds(self):
        with open(os.path.join(os.path.dirname(HERE), "settings.json")) as f:
            env = json.load(f)["env"]
        for name in ("BASH_DEFAULT_TIMEOUT_MS", "BASH_MAX_TIMEOUT_MS", "CLAUDE_CODE_MCP_AUTO_BACKGROUND_MS"):
            self.assertEqual(env.get(name), "60000", name)


if __name__ == "__main__":
    unittest.main()
