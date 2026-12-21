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
import time
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import ais  # noqa: E402
import launch  # noqa: E402
import outside_talk  # noqa: E402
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

    def opened(self, nn: str, ai: str, by: str):
        """Session BY's launch page opens seat NN on AI, which reads its first message; returns what hands it a line."""
        top = os.path.join(self.work.name, nn)
        sid, row = f"run-{nn}", {"uid": 1, "n": nn, "name": "walk steps drawer", "ai": ai, "status": "booting",
                                 "message": "Read the brief, whole, and draw."}
        runs = {SID[n]: {"status": "idle", "pid": 100 + int(n)} for n in SID}
        for p in (patch.object(launch, "load", return_value=[row]), patch.object(launch, "moves", return_value=[]),
                  patch.object(launch, "layouts", return_value=[]), patch.object(launch, "launcher", return_value=by),
                  patch.object(launch, "place", return_value=f"P{nn}"), patch.object(launch, "mark"),
                  patch.object(launch, "follow"), patch.object(launch, "note"), patch.object(panes, "settle"),
                  patch.object(launch.uuid, "uuid4", return_value=sid),
                  patch.object(ais, "RUNS", os.path.join(top, "runs")), patch.object(ais, "folder", lambda word: top),
                  patch.object(panes, "ids", return_value={f"P{nn}"}), patch.object(outside_talk, "GEMINI", top),
                  patch.object(registry, "claude_records", side_effect=lambda fresh=False: runs)):
            p.start()
            self.addCleanup(p.stop)
        runs[sid] = {"status": "idle", "pid": 100 + int(nn), "startedAt": (time.time() - 60) * 1000}
        launch.opening(by, [])
        self.held[nn] = {**registry.loaded(os.path.join(registry.folder(nn), registry.RECORD)), **ties.tie(by, self.held)}
        if ai.startswith("codex"):
            file = os.path.join(top, "sessions", time.strftime("%Y/%m/%d"), "rollout-mine.jsonl")
            shape = lambda at, words: {"timestamp": at, "type": "event_msg", "payload": {
                "type": "item_completed", "item": {"type": "UserMessage", "content": [{"type": "text", "text": words}]}}}
        else:
            registry.write_whole(os.path.join(registry.folder(nn), registry.STATE), json.dumps({"conversation_id": "abc"}))
            file = os.path.join(top, "brain", "abc", ".system_generated", "logs", "transcript_full.jsonl")
            shape = lambda at, words: {"created_at": at, "type": "USER_INPUT",
                                       "content": f"<USER_REQUEST>\n{words}\n</USER_REQUEST>\n<ADDITIONAL_METADATA>x"}
        os.makedirs(os.path.dirname(file))

        def reads(words: str) -> None:
            with open(file, "a") as f:
                f.write(json.dumps(shape(datetime.datetime.now(datetime.timezone.utc).isoformat(), words)) + "\n")
        with open(os.path.join(registry.folder(nn), registry.FIRST)) as f:
            reads(f.read().strip())
        return reads

    # Guards: a session refused its own Codex drawer, whose launch message, riding its start command, read as mine.
    def test_a_session_types_into_the_outside_ai_it_launched(self):
        for nn, ai in (("09", "codex-1"), ("14", "gemini-1")):
            with self.subTest(ai):
                self.opened(nn, ai, "30")
                out, err, code = self.say(nn, "The step opens as another screen now. Read the brief again.", by="30")
                self.assertEqual((err, code), ("", 0))

    # Guards: a kept line read as mine: the door reads a conversation twice, and the first reading used it up.
    def test_a_line_kept_as_anothers_never_holds_a_claude_session(self):
        typist.note("07", "Read your mission.", "30")
        self.mine("07", [(0, "Read your mission.")])
        self.assertEqual(self.say("07", "Check the field name.", by="30")[1:], ("", 0))

    # Guards: a launch message kept as its launcher's hiding a line I then type there by hand.
    def test_a_line_i_type_by_hand_into_an_outside_ai_holds_it(self):
        for nn, ai in (("09", "codex-1"), ("14", "gemini-1")):
            with self.subTest(ai):
                reads = self.opened(nn, ai, "30")
                typist.note(nn, "Draw the phone too.", "30")
                reads("Draw the phone too.")
                self.assertEqual(self.say(nn, "Read the brief again.", by="30")[2], 0)
                reads("Make the step wider.")
                out, err, code = self.say(nn, "Read the brief again.", by="30")
                self.assertEqual(code, 1)
                self.assertIn(f"Refused: I typed into session {nn} within 30 minutes", err)

    # Guards: about 35 launches and messages a day refused over their wording alone.
    def test_wording_refuses_no_line(self):
        self.mine("30", [(2, "Session 13 drives session 07. Ask session 07 for its report.")])
        for line in ("Go on with your work.", "Session 07 and 13 both wait.", "I expect session 07 to finish both."):
            self.assertEqual(self.say("07", line, by="30")[2], 0, line)
        self.assertEqual(self.say("07", "Then halt.", by="30")[2], 1)
        # "Send it", naming no session, sends the draft shown before it, past a wave and my own typing.
        self.wave()
        self.mine("07", [(5, "Rename the field to amount.")])
        self.mine("30", [(1, "Send it.")])
        self.assertEqual(self.say("07", "Check the field name.", by="30")[2], 0)

    # Guards: my yes to a Ruling telling a session was refused, and the session drafted instead of sending.
    def test_my_words_telling_a_session_send_and_tell_me_sends_nothing(self):
        self.mine("07", [(5, "Rename the field to amount.")])

        def sent(words: str, before: str = "") -> bool:
            self.mine("30", [(1, words)])
            if before:
                with open(self.held["30"]["transcript"]) as f:
                    mine = f.read()
                with open(self.held["30"]["transcript"], "w") as f:
                    f.write(json.dumps({"type": "assistant", "message": {"content": [{"type": "text", "text": before}]}})
                            + "\n" + mine)
            return self.say("07", "Check the field name.", by="30")[2] == 0

        with self.subTest("my yes"):
            self.assertTrue(sent("Yes", "**Your move**\n\nRuling: I tell session 07 generation 3 is locked."))
        for words in ("Just tell it not to launch the next stage.", "Just tell it to hold the next stage.",
                      "Can you tell them to wait?", "Please tell your lead the same."):
            with self.subTest(words):
                self.assertTrue(sent(words))
        for words in ("Tell me where we stand.", "Can you please tell me which session is late?",
                      "I could not tell which session drew it.", "I can't tell it apart from the other.",
                      "Don't tell it yet.", "What do I tell them?", "One page must show the reader one theme."):
            with self.subTest(words):
                self.assertFalse(sent(words))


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

    # Guards: AB-4: 1100's resume typed "Resume the drive." through lib/panes.py's say, its typer kept nowhere, so a close read it as mine.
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

    # Bug: a press of Send on a session's page read as me talking with it, so its next ask never woke its driver.
    def test_only_a_sentence_i_typed_is_talk(self):
        with tempfile.TemporaryDirectory() as tmp:
            talk = os.path.join(tmp, "talk.jsonl")
            now = time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime(time.time() + 2))
            for line, press, heard in (("Why does it wait on a question?", False, True), ("yes", False, True),
                                       ("/1-team", False, False), ("/thinker-advisor 03", False, False),
                                       ("/3-thinker my themes and who sees them", False, True),
                                       ("/1-team Side note: keep both looks.", True, False), ("Go on.", True, False)):
                with self.subTest(line):
                    if press:
                        with panes.pressed():
                            panes.say("P07", line)
                    with open(talk, "w") as f:
                        f.write(json.dumps({"type": "user", "timestamp": now, "message": {"content": line}}) + "\n")
                    with patch.object(registry, "entries", return_value={"07": {"transcript": talk}}):
                        self.assertEqual(typist.talking("07", "13"), heard)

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


class BackgroundTest(unittest.TestCase):
    # Guards: a background session took seat 03 naming the pane it left, session 07's, and no Send reached it.
    BG = {"pid": 1730, "sessionId": SID["05"], "kind": "bg", "jobId": "c683590a"}
    PANES = {"P07": "/dev/ttys003", "PA": "/dev/ttys009"}

    def look(self, procs: dict):
        return (patch.object(registry, "claude_records", lambda fresh=False: {SID["05"]: self.BG}),
                patch.object(panes.ports, "everything", lambda: procs),
                patch.object(panes, "terminals", lambda within=0: self.PANES),
                patch.object(registry, "repane", lambda nn, p: self.repaned.append(p)))

    def test_a_background_seat_reaches_its_attach_pane_and_never_the_pane_it_left(self):
        self.repaned, record = [], {"number": "03", "session_id": SID["05"], "pane": "P07"}
        none = {1730: (1726, "", "ttys007", "claude bg-spare --bg-spare x.sock")}
        shown = {**none, 9: (8, "", "ttys009", "claude attach c683590a")}
        with ExitStack() as s:
            [s.enter_context(p) for p in self.look(none)]
            self.assertEqual(panes.pane(record, 1730), "")
        with ExitStack() as s:
            [s.enter_context(p) for p in self.look(shown)]
            self.assertEqual(panes.pane(record, 1730), "PA")
        self.assertEqual(self.repaned, ["", "PA"])

    def test_a_background_session_claims_no_pane_from_its_inherited_iterm_id(self):
        self.repaned = []
        none = {1730: (1726, "", "ttys007", "claude bg-spare --bg-spare x.sock")}
        with ExitStack() as s:
            [s.enter_context(p) for p in self.look(none)]
            s.enter_context(patch.dict(os.environ, {"CLAUDE_PID": "1730", "ITERM_SESSION_ID": "w1t0p3:P07"}))
            self.assertEqual(panes.me(), "")


class CeilingTest(unittest.TestCase):
    # Guards: a hung check held its session for 10 minutes; no call holds a session past 60 seconds.
    def test_no_foreground_call_holds_a_session_past_60_seconds(self):
        with open(os.path.join(os.path.dirname(HERE), "settings.json")) as f:
            env = json.load(f)["env"]
        for name in ("BASH_DEFAULT_TIMEOUT_MS", "BASH_MAX_TIMEOUT_MS", "CLAUDE_CODE_MCP_AUTO_BACKGROUND_MS"):
            self.assertEqual(env.get(name), "60000", name)


if __name__ == "__main__":
    unittest.main()
