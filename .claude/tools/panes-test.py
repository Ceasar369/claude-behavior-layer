#!/usr/bin/env python3
"""Check panes.py say types a line once, names a busy reader as typed, and keeps an advised team's lead for its advisor."""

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
import successor  # noqa: E402

SPEC = importlib.util.spec_from_file_location("panes_tool_test", os.path.join(HERE, "panes.py"))
TOOL = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(TOOL)

SID = {n: f"aaaaaaaa-0000-0000-0000-0000000000{n}" for n in ("05", "07", "13", "20", "21", "30")}
TITLES = {"05": "05-advisor", "07": "07-docs", "13": "13-driver", "20": "20-lead", "21": "21-walker", "30": "30-other"}


class Say(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.held = {n: {"number": n, "title": TITLES[n], "session_id": SID[n], "transcript": ""} for n in SID}
        self.held["21"]["by"] = "20"
        self.status = {n: "idle" for n in SID}
        self.typed = []
        for p in (patch.object(registry, "WORK", self.work.name),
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
        self.assertEqual(self.say("20", "Session 21 reports: journey 3 walked.", by="21")[2], 0)
        self.assertEqual(len(self.typed), 2)

    def test_a_lead_no_advisor_lists_takes_any_line(self):
        self.advise("07")
        self.assertEqual(self.say("20", "Launch stage B.", by="30")[2], 0)

    def test_a_line_from_outside_any_session_is_typed(self):
        self.advise("20")
        self.assertEqual(self.say("20", "Launch stage B.")[2], 0)


if __name__ == "__main__":
    unittest.main()
