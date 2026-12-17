#!/usr/bin/env python3
"""Check panes.py say: typed once, its doors kept, and a line reaching a session behind a running call."""

import datetime
import importlib.util
import io
import json
import os
import shutil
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
import ties  # noqa: E402
import typist  # noqa: E402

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
        self.held["21"].update(ties.tie("20", self.held))
        self.status = {n: "idle" for n in SID}
        self.typed = []
        for p in (patch.object(registry, "WORK", self.work.name), patch.object(registry, "ROOT", self.work.name),
                  patch.object(registry, "entries", side_effect=lambda: self.held),
                  patch.object(registry, "claude_records", side_effect=lambda fresh=False: {
                      SID[n]: {"status": self.status[n], "pid": 100 + int(n)} for n in SID}),
                  patch.object(panes, "pane", side_effect=lambda mine, pid, fresh: f"P{mine['number']}"),
                  patch.object(panes, "anchor", side_effect=lambda to: f"P{int(to):02d}"),
                  patch.object(panes, "ids", return_value={f"P{n}" for n in SID}),
                  patch.object(panes, "say", side_effect=lambda at, line, enter=True, **_: self.typed.append((at, line))
                               or True),
                  patch.object(plans, "plan", side_effect=lambda nn: {"stages": [{"missions": []}]}
                               if nn == "20" else {"stages": []}),
                  patch.object(TOOL.time, "sleep")):
            p.start()
            self.addCleanup(p.stop)

    def say(self, to: str, line: str, by: str = "", *flags: str) -> tuple:
        """`panes.py say --to TO --line LINE FLAGS`, run by session BY: (stdout, stderr, exit code)."""
        out, err, code = io.StringIO(), io.StringIO(), 0
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_SESSION_ID"}
        env.update({"CLAUDE_CODE_SESSION_ID": SID[by]} if by else {})
        with patch.object(sys, "argv", ["panes.py", "say", "--to", to, "--line", line, *flags]), \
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
        # An idle pane: its pane alone, nothing on stderr.
        self.status["07"] = "idle"
        out, err, code = self.say("7", "Go on.")
        self.assertEqual((out, err, code), ("P07\n", "", 0))
        self.assertEqual(len(self.typed), 2)


class AdvisedTest(Say):
    # Guards: Wave 11, item 37: an advised team's lead hears through its advisor alone.
    def test_another_session_typing_into_an_advised_lead_is_refused(self):
        self.advise("20")
        out, err, code = self.say("20", "Launch stage B.", by="30")
        self.assertEqual((out, code, self.typed), ("", 1, []))
        self.assertIn("Refused", err)
        self.assertIn("session 05", err)
        self.assertIn("Nothing was typed", err)
        # A line from outside any session is typed.
        self.assertEqual(self.say("20", "Launch stage B.")[2], 0)
        # A lead no advisor lists takes any line.
        self.advise("07")
        self.assertEqual(self.say("20", "Launch stage B.", by="30")[2], 0)

    # Guards: "message session 3", my own ask, was refused twice, its team advised.
    def test_my_words_naming_an_advised_lead_open_it_and_its_advisor_hears(self):
        self.advise("20")
        mine, line = "Tell session 20 to launch stage B.", "Launch stage B."
        with patch.object(panes, "mine_in", side_effect=lambda nn, held: [(mine, "2026", mine)] if nn == "30" else []):
            self.assertEqual(self.say("20", line, by="30")[2], 0)
        self.assertEqual(self.typed, [("P20", line), ("P05", f"Session 30 typed into session 20, on my word: {line}")])

    # Guards: a lead's thinker refused its answer, so each one climbed the driver.
    def test_its_advisor_drive_chain_and_drives_thinker_type_into_it(self):
        self.advise("20")
        self.assertEqual(self.say("20", "Launch stage B.", by="05")[2], 0)
        self.assertEqual(len(self.typed), 1)
        successor.take("13", ["20"])
        self.assertEqual(self.say("20", "Go on with stage B.", by="13")[2], 0)
        self.assertEqual(self.say("20", "Session 21 reports: its work is done.", by="21")[2], 0)
        self.assertEqual(len(self.typed), 3)
        for nn, got in (("20", {"by": "13", "by_session": SID["13"]}), ("13", {"thinker": "07"})):
            os.makedirs(os.path.join(registry.folder(nn), "drive"))
            with open(os.path.join(registry.folder(nn), "drive", "drive.json"), "w") as f:
                json.dump(got, f)
        self.assertEqual(self.say("20", "Session 07, my thinker, answers that the trial is 3 days.", by="07")[2], 0)
        self.assertEqual(len(self.typed), 4)
        self.assertEqual(self.say("20", "Launch stage B.", by="30")[2], 1)
        self.assertEqual(len(self.typed), 4)
        # A lead types into its thinker's pane.
        self.advise("20", "07")
        self.assertEqual(self.say("07", "Session 20, my team's lead, asks what no rule settles.", by="20")[2], 0)


class DoorTest(Say):
    """One session types into another. Each transcript holds lines of mine, minutes ago."""

    def setUp(self):
        super().setUp()
        for nn in ("07", "30"):
            os.makedirs(registry.folder(nn), exist_ok=True)
            with open(os.path.join(registry.folder(nn), registry.RECORD), "w") as f:
                json.dump({"number": nn, "pane": f"P{nn}", "claimed": "2000-01-01T00:00:00"}, f)
            self.held[nn]["transcript"] = os.path.join(self.work.name, f"{nn}.jsonl")
            self.mine(nn, [])

    def mine(self, nn: str, lines: list) -> None:
        """Session NN's transcript: each (minutes ago, my words)."""
        now = datetime.datetime.now(datetime.timezone.utc)
        with open(self.held[nn]["transcript"], "w") as f:
            for ago, words in lines:
                f.write(json.dumps({"type": "user", "message": {"content": words},
                                    "timestamp": (now - datetime.timedelta(minutes=ago)).isoformat()}) + "\n")

    def wave(self, sent: str = "") -> None:
        os.makedirs(os.path.join(registry.folder("07"), "waves"), exist_ok=True)
        with open(os.path.join(registry.folder("07"), "waves", "wave-1.md"), "w") as f:
            f.write(f"# Wave 1\nsent: {sent}\n\n## 1 · Yes. Keep it.\nquestion: Keep it?\nagree:\nfeedback:\n")

    # Guards: a session drafted another's answer while that one's wave waited on my page.
    def test_a_waiting_wave_refuses_a_typed_line_but_send_and_stop(self):
        self.wave()
        out, err, code = self.say("07", "Item 1: agree.", by="30")
        self.assertEqual((out, code, self.typed), ("", 1, []))
        self.assertIn("wave 1 waits on my page", err)
        self.assertIn("propose 07 --item N --agree|--feedback --by 30", err)
        self.assertIn("propose 07 --note --by 30", err)
        # Send's own line, a stop, and a line from outside any session, as my buttons type, pass.
        for line, by in (("/clarify-items", "30"), ("/9-stop", "30"), ("Item 1: agree.", "")):
            self.assertEqual(self.say("07", line, by=by)[2], 0, line)
        # Sent, the wave holds nothing.
        self.wave(sent="yes")
        self.assertEqual(self.say("07", "Item 1: agree.", by="30")[2], 0)

    # Guards: a session involved another while I worked with that one.
    def test_a_session_i_typed_into_lately_is_refused_unless_driven_or_named(self):
        self.mine("07", [(5, "Rename the field to amount.")])
        out, err, code = self.say("07", "Check the field name.", by="30")
        self.assertEqual((code, self.typed), (1, []))
        self.assertIn("within 30 minutes", err)
        self.assertIn('"Send to session 07."', err)
        # Its driver types into it.
        successor.take("13", ["07"])
        self.assertEqual(self.say("07", "Check the field name.", by="13")[2], 0)
        # My newest message to the sender names it.
        self.mine("30", [(1, "Ask session 07 for its field name.")])
        self.assertEqual(self.say("07", "Tell me your field name. Which is it?", by="30")[2], 0)
        # Lines I had asked for were refused: the session's own reply, and a record the
        # harness adds, read as my newest message.
        with open(self.held["30"]["transcript"], "a") as f:
            f.write(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": "Typing it."}]},
                                "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()}) + "\n")
            f.write(json.dumps({"type": "api-request-blob",
                                "message": {"content": "Concise output style is active."}}) + "\n")
        self.assertEqual(self.say("07", "Tell me your field name. Which is it?", by="30")[2], 0)
        # My line there, past 30 minutes, holds nothing.
        self.mine("30", [])
        self.mine("07", [(45, "Rename the field to amount.")])
        self.assertEqual(self.say("07", "Check the field name.", by="30")[2], 0)

    # Guards: a session typed to another, dropping my ruling on who drives whom.
    def test_my_sentences_naming_the_reader_ride_whole_calling_it_you(self):
        self.mine("30", [(2, "Session 13 drives session 07. Ask session 07 for its report. Then rest.")])
        out, err, code = self.say("07", "Go on with your work.", by="30")
        self.assertEqual((code, self.typed), (1, []))
        self.assertIn("  Session 13 drives session 07.\n  Ask session 07 for its report.\n", err)
        self.assertNotIn("Then rest", err)
        whole = "Session 13 drives you. Send me your report."
        self.assertEqual(self.say("07", f"Session 30 asks: {whole}", by="30")[2], 0)
        # Left out on purpose, with its why, shown to me.
        out, err, code = self.say("07", "Send me your report.", "30", "--dropped", "Session 13 stopped.")
        self.assertEqual(code, 0)
        self.assertIn("Dropped my ruling: Session 13 stopped.", err)
        # Carried once, the ruling holds no later line.
        typist.note("07", whole, "30")
        self.assertEqual(self.say("07", "Any news?", by="30")[2], 0)

    # Guards: my "Send this message right now" to a session was refused as a dropped ruling.
    def test_my_words_asking_the_send_pass_its_doors(self):
        self.wave()
        self.mine("07", [(5, "Rename the field to amount.")])
        self.mine("30", [(1, "Send this message right now to session 07. Session 13 drives session 07.")])
        out, err, code = self.say("07", "The field is late.", by="30")
        self.assertEqual(code, 1)
        self.assertNotIn("Send this message", err)
        self.assertIn("  Session 13 drives session 07.\n", err)
        self.assertEqual(self.say("07", "The field is late. Session 13 drives you.", by="30")[2], 0)
        # "Send it", naming no session, sends the draft shown before it.
        self.mine("30", [(1, "Send it.")])
        self.assertEqual(self.say("07", "Check the field name.", by="30")[2], 0)

    # Guards: a line typed to a session spoke of that session by its number, as a stranger.
    def test_a_line_calls_its_own_reader_you(self):
        self.mine("30", [(2, "I expect session 07 to finish both. Session 07 writes its report, and is done by noon.")])
        # Even my whole words, dictated, say "you" to their reader.
        out, err, code = self.say("07", "I expect session 07 to finish both.", by="30")
        self.assertEqual((code, self.typed), (1, []))
        self.assertIn('"I expect session 07 to finish both."', err)
        self.assertIn('Write "you"', err)
        # Half of it is still a ruling dropped.
        self.assertIn("  Session 07 writes its report, and is done by noon.\n",
                      self.say("07", "I expect you to finish both.", by="30")[1])
        self.assertEqual(self.say("07", "I expect you to finish both. You write your report, and are done by noon.",
                                  by="30")[2], 0)
        self.mine("30", [])
        for line in ("You, session 07, go first. Session 13 follows.", "You are session 07.",
                     "Sessions 13 and 30 wait on you.", "Read `session 07` in the log.",
                     "I said \"session 07 goes first\"."):
            self.assertEqual(self.say("07", line, by="30")[2], 0, line)
        for line in ("Sessions 07 and 13 both wait.", "Session 7's wave is yours."):
            self.assertEqual(self.say("07", line, by="30")[2], 1, line)


class SendNowTest(Say):
    """A session works, its conversation holding the calls and the queue each test writes."""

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

    # Guards: my words to a session waited behind its own foreground wait until I pressed Escape.
    def test_a_line_queued_behind_a_running_command_is_sent_now(self):
        self.talk(self.call("Bash"), self.queue())
        self.assertEqual(self.later(), [("P07", ("send-now",))])
        # A subagent beside it moves too.
        self.pressed.clear()
        self.talk(self.call("Bash"), self.call("Agent", "t2"), self.queue())
        self.assertEqual(len(self.later()), 1)

    def test_a_line_is_never_pressed_but_behind_a_running_command(self):
        # A session writing only words is never cut.
        self.talk(self.call("Bash"), self.ends(), self.queue())
        self.assertEqual(self.later(), [])
        # A line already read.
        self.talk(self.call("Bash"), self.queue(), self.queue("remove"))
        self.assertEqual(self.later(), [])
        self.talk(self.call("Bash"), self.queue(), {"type": "queue-operation", "operation": "dequeue"})
        self.assertEqual(self.later(), [])
        # A browser call.
        self.talk(self.call("Bash"), self.call("mcp__playwright__browser_click", "t2"), self.queue())
        self.assertEqual(self.later(), [])
        # Another line queued is not this one.
        self.talk(self.call("Bash"), self.queue(content="Other words."))
        self.assertEqual(self.later(), [])
        # A command waits for the turn, and an idle session takes the line.
        self.talk(self.call("Bash"), self.queue(content="/session-report"))
        self.assertEqual(self.later("/session-report"), [])
        self.status["07"] = "idle"
        self.talk(self.call("Bash"), self.queue())
        self.assertEqual(self.later(), [])


class TypedTest(unittest.TestCase):
    """A session sits in its pane, P07. lib/panes.py's say types into it, iTerm stubbed."""

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        for p in (patch.object(registry, "WORK", self.work.name), patch.object(registry, "ROOT", self.work.name),
                  patch.object(panes, "write", return_value=True), patch.object(panes.time, "sleep"),
                  patch.object(sendnow, "after")):
            p.start()
            self.addCleanup(p.stop)
        self.claim("07", "2026-12-09T21:00:00")

    def claim(self, nn: str, at: str) -> None:
        os.makedirs(registry.folder(nn), exist_ok=True)
        with open(os.path.join(registry.folder(nn), registry.RECORD), "w") as f:
            json.dump({"number": nn, "pane": f"P{nn}", "claimed": at}, f)

    def typer(self, line: str) -> str:
        """Who that session's close reads as typing LINE: "" is me."""
        return typist.typer(typist.into("07"), line, "2999")

    # Guards: AB-4: 1100's resume typed "Resume the drive." through lib/panes.py's say, kept nowhere, so a close read it as mine.
    def test_a_line_typed_with_no_press_of_mine_reads_as_not_mine(self):
        self.assertTrue(panes.say("P07", "Resume the drive."))
        self.assertEqual(self.typer("Resume the drive."), typist.TOOL)
        # A typer named is kept as itself.
        panes.say("P07", "Session 13, my driver, reports E2 done.", by="13")
        self.assertEqual(self.typer("Session 13, my driver, reports E2 done."), "13")
        # A press of mine on 1100 stays mine, and so does a line left in the prompt for me to send.
        with panes.pressed():
            panes.say("P07", "Go on.")
        panes.say("P07", "My draft.", enter=False)
        self.assertEqual((self.typer("Go on."), self.typer("My draft.")), ("", ""))

    def test_a_seats_typed_lines_go_with_it(self):
        panes.say("P07", "Resume the drive.")
        # A new claim of 07 reads none of the last seat's lines.
        self.claim("07", "2999-01-01T00:00:00")
        self.assertEqual(typist.into("07"), [])
        # Its seat stopped, its file goes at the next line typed anywhere.
        shutil.rmtree(registry.folder("07"))
        self.claim("13", "2026-12-09T21:00:00")
        panes.say("P13", "Resume the drive.")
        self.assertEqual(sorted(os.listdir(os.path.dirname(typist.path("13")))), ["13.jsonl"])


class CeilingTest(unittest.TestCase):
    # Guards: a hung check held its session for 10 minutes; no call holds a session past 60 seconds.
    def test_no_foreground_call_holds_a_session_past_60_seconds(self):
        with open(os.path.join(os.path.dirname(HERE), "settings.json")) as f:
            env = json.load(f)["env"]
        for name in ("BASH_DEFAULT_TIMEOUT_MS", "BASH_MAX_TIMEOUT_MS", "CLAUDE_CODE_MCP_AUTO_BACKGROUND_MS"):
            self.assertEqual(env.get(name), "60000", name)


if __name__ == "__main__":
    unittest.main()
