#!/usr/bin/env python3
"""Check successor.py's close and its take's check of my word, on a made-up sessions folder of its own."""

import contextlib
import importlib.util
import io
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import finish  # noqa: E402
import hear  # noqa: E402
import iterm  # noqa: E402
import outside_talk  # noqa: E402
import page  # noqa: E402
import panes  # noqa: E402
import registry  # noqa: E402
import serve  # noqa: E402
import ties  # noqa: E402
import warm  # noqa: E402

spec = importlib.util.spec_from_file_location("successor_tool_test", os.path.join(HERE, "successor.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

# The door every line passes, kept before a test stubs it.
SAY = panes.say

DRIVER, SESSION = "09", "30"
TAKEN = "2026-11-22T13:00:00"

# A real session's command, from its transcript, word for word.
AT_1950 = r'''python3 .claude/tools/clarify-page.py close 20 && cat >> .claude/state/sessions/20/hunt/agreed/agenda.md <<'EOF'

## Wave 21, items 73 to 75, all agreed

- 73 · `agenda-triage` and `protocol-triaging-the-agenda.md` retire, after tonight's build, through F3. `agenda` drops its route; `.claude/tools/export.py` drops its line. Git keeps both.
- 74 · Agenda's duplicates keep one home each: the triage protocol over `agenda-triage`, twice; the README over the triage protocol, and over the agenda protocol; `agenda` and `agenda-write` both stay.
- 75 · Every row of `hunt/findings/agenda.md`'s "Wrongly written" is fixed. Three of its quotes drifted lines: read each line again first.
EOF
echo "- Wave 21, item 73: retire \`agenda-triage\` and \`protocol-triaging-the-agenda.md\`; \`agenda\` drops its route; \`.claude/tools/export.py\` drops its line." >> .claude/state/sessions/20/missions/F3-process-rules.md
python3 .claude/tools/panes.py say --to 26 --line "Session 20's wave 21 is agreed, appended to .claude/state/sessions/20/hunt/agreed/agenda.md under 'Wave 21'. Land items 74 and 75 before 22:30, the same way. Item 73 is not yours: agenda-triage retires after tonight, so change in it only what 74 and 75 name. Add one Run line per item, and report again."; python3 - <<'EOF'
t=open(".claude/state/sessions/20/hunt/findings/walking.md").read()
s=t[t.index("## Scattered"):t.index("## Wrongly written")]
for l in s.splitlines():
    if l.startswith("| ") and "---" not in l and "Way" not in l[:8] and "The one" not in l[:10]:
        c=[x.strip() for x in l.split("|")[1:-1]]
        if len(c)>=5: print("WAY:",c[0][:70],"\nRULE:",c[2][:330],"\nCASES:",c[3][:380],"\nDEF:",c[4][:220],"\n")
EOF'''


def stamp(hh_mm: str) -> str:
    """A record's timestamp at HH:MM on TAKEN's day, on this Mac's clock."""
    import datetime
    at = datetime.datetime.strptime(f"2026-11-22T{hh_mm}:00", "%Y-%m-%dT%H:%M:%S").astimezone()
    return at.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def typed(hh_mm: str, text: str, n: int) -> dict:
    return {"type": "user", "uuid": f"u{n}", "parentUuid": f"a{n - 1}", "timestamp": stamp(hh_mm),
            "message": {"role": "user", "content": text}}


def said(hh_mm: str, text: str, n: int, command: str = "") -> dict:
    content = [{"type": "text", "text": text}]
    if command:
        content.append({"type": "tool_use", "name": "Bash", "input": {"command": command}})
    return {"type": "assistant", "uuid": f"a{n}", "parentUuid": f"u{n}", "timestamp": stamp(hh_mm),
            "message": {"role": "assistant", "content": content}}


class CloseTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        work = os.path.join(self.root.name, ".claude", "state", "sessions")
        os.makedirs(work)
        self.held, self.typed, self.state = {}, [], {"kind": "done", "at": "2026-11-22T14:00:00",
                                                     "reset": 0, "move": "Action: stop this session."}
        self.ship = ("", False)
        for p in (patch.object(registry, "ROOT", self.root.name), patch.object(registry, "WORK", work),
                  patch.object(registry, "entries", side_effect=lambda: dict(self.held)),
                  patch.object(registry, "claude_records", return_value={}),
                  # The save runs 8-ship.py on the real project, so no test here starts it.
                  patch.object(tool.successor, "saved", side_effect=lambda nn: self.ship),
                  patch.object(finish, "read", side_effect=lambda n, since="": dict(self.state)),
                  patch.object(page, "typable", side_effect=lambda n, ok: (
                      ("", self.held[n], f"pane-{n}") if n in self.held else (f"There is no session {n}.", {}, ""))),
                  patch.object(panes, "say", side_effect=self.say), patch.object(panes, "write", return_value=True),
                  patch.object(panes.time, "sleep"), patch.object(panes.sendnow, "after"),
                  patch.object(hear, "until", side_effect=lambda check, *a, **k: check())):
            p.start()
            self.addCleanup(p.stop)
        self.seat(DRIVER, "driver", [])
        self.seat(SESSION, "drive-chain", [typed("12:55", "Read your mission, E3.", 1),
                                           said("13:30", "Done.\n\nYour move: Action: stop this session.", 1)])
        self.put(f"{DRIVER}/driving.json", {SESSION: {"topic": "", "taken": TAKEN, "title": f"{SESSION}-drive-chain",
                                                      "session": f"sid-{SESSION}", "bookmark": ""}})

    def say(self, pane: str, line: str, *a, **k) -> bool:
        """A line typed into a pane, through the real door, iTerm stubbed. The stop ends its session: its record goes."""
        self.typed.append((pane, line))
        if line == tool.STOP:
            n = pane.removeprefix("pane-")
            self.held.pop(n, None)
            import shutil
            shutil.rmtree(registry.folder(n), ignore_errors=True)
        return SAY(pane, line, *a, **k)

    def put(self, rel: str, body) -> str:
        path = os.path.join(registry.WORK, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(body if isinstance(body, str) else json.dumps(body))
        return path

    def seat(self, nn: str, title: str, records: list) -> None:
        """Session NN, claimed, its transcript holding RECORDS."""
        path = os.path.join(self.root.name, f"sid-{nn}.jsonl")
        self.held[nn] = {"number": nn, "title": f"{nn}-{title}", "session_id": f"sid-{nn}", "transcript": path}
        self.put(f"{nn}/record.json", self.held[nn])
        self.talk(nn, records, fresh=True)

    def talk(self, nn: str, records: list, fresh: bool = False) -> None:
        with open(self.held[nn]["transcript"], "w" if fresh else "a") as f:
            for d in records:
                f.write(json.dumps(d) + "\n")

    def close(self, nn: str = SESSION, by: str = DRIVER, more: list | None = None, dry: bool = False) -> tuple:
        out, code = io.StringIO(), 0
        with contextlib.redirect_stdout(out):
            try:
                tool.main_close(nn, by, more, dry)
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else (print(e.code) or 1)
        return out.getvalue(), code

    def reported(self) -> None:
        self.put(f"{SESSION}/report.md", "# E3 · read to 2026-11-22T14:00:00\n")

    def kept(self) -> str:
        return os.path.join(registry.folder(DRIVER), "reports", f"{SESSION}-drive-chain")

    def fresh(self) -> None:
        """A new made-up sessions folder, as setUp builds it."""
        self.doCleanups()
        self.setUp()

    # Guards: ending a session that still waits on me, the close no longer refusing it; ending a session still
    # working, blocked, capped, erring or full
    def test_close_refuses_a_session_i_still_speak_to_or_still_working(self):
        self.reported()
        cases = {
            "a wave of its own not closed": lambda: self.put(
                f"{SESSION}/waves/wave-1.md", "# Wave 1\n\nsent: yes\n\n## 1 · Which name\n\nquestion: Which?\n"),
            "an item it moved to chat": lambda: (
                self.put(f"{SESSION}/waves/wave-1.md",
                         "# Wave 1\n\nsent: yes\nclosed: yes\n\n## 1 · Which name\n\nquestion: Which?\n"
                         "feedback: This one moves to chat. My answer comes there. Go on with everything else.\n"),
                self.talk(SESSION, [typed("13:40", "/clarify-items", 2), said("13:41", "Folded.", 2)])),
            "a ruling its last turn asks of me": lambda: self.state.update(
                kind="asking", move="Ruling: keep the name `close`."),
            "my own typing since": lambda: self.talk(SESSION, [typed("13:50", "Also rename the flag, please.", 3)]),
        }
        named = {"a wave of its own not closed": "its wave 1 is not closed",
                 "an item it moved to chat": "moved to chat",
                 "a ruling its last turn asks of me": "its last turn asks of me: Ruling",
                 "my own typing since": "I typed into it at 13:50"}
        for why, make in cases.items():
            with self.subTest(why):
                self.setUp()
                self.reported()
                make()
                dry = self.close(dry=True)
                self.assertFalse(os.path.exists(self.kept()), why)
                out, code = self.close()
                # Read dry, it answers the same first line, and keeps nothing.
                self.assertEqual((dry[0].split("\n")[0], dry[1]), (out.split("\n")[0], code))
                self.assertEqual(code, 1, out)
                self.assertIn(f"Refused {SESSION}: I still speak to session {SESSION}", out)
                self.assertIn(named[why], out)
                self.assertEqual([t for t in self.typed if t[1] == tool.STOP], [], why)
                self.assertIn(SESSION, self.held, why)
        self.fresh()
        self.reported()
        for kind in ("working", "blocked", "capped", "error", "full"):
            with self.subTest(kind):
                self.state = {"kind": kind, "at": None, "reset": 0, "move": ""}
                out, code = self.close()
                self.assertEqual(code, 1, out)
                self.assertIn("still", out)
                self.assertEqual(self.typed, [])
                self.assertIn(SESSION, self.held)

    # Guards: a driven session's own stop asked of me, which refused its driver's close and cost me two turns.
    def test_a_last_turn_asking_only_its_own_stop_never_holds_its_drivers_close(self):
        for move in ("Ruling: I stop this session, since nothing else waits on it.",
                     f"Ruling: stop session {SESSION}.", "Action: type `/9-stop`.",
                     f"Wait: session {DRIVER}, my driver, stops me."):
            with self.subTest(move=move):
                self.fresh()
                self.reported()
                self.state.update(kind="asking", move=move)
                out, code = self.close()
                self.assertEqual(code, 0, out)
                self.assertEqual(self.typed, [(f"pane-{SESSION}", tool.STOP)])
        for move in (f"Ruling: I stop session {SESSION} and processes 21627, 21628.",
                     "Ruling: I stop this session, then deploy b50e1eaa."):
            with self.subTest(move=move):
                self.fresh()
                self.reported()
                self.state.update(kind="asking", move=move)
                out, code = self.close()
                self.assertEqual(code, 1, out)
                self.assertIn(f"its last turn asks of me: {move}", out)

    # Guards: a driver's close refused over my line, though a turn of the session had already answered it.
    def test_a_line_of_mine_holds_the_close_only_until_a_turn_of_the_session_ends_after_it(self):
        self.reported()
        self.talk(SESSION, [typed("13:50", "Also rename the flag, please.", 3)])
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn("I typed into it at 13:50", out)
        self.assertIn(SESSION, self.held)
        self.talk(SESSION, [said("13:52", "Renamed.\n\nYour move: Wait: session 09 checks E3.", 3)])
        out, code = self.close()
        self.assertEqual(code, 0, out)
        self.assertIn((f"pane-{SESSION}", tool.STOP), self.typed)
        self.assertNotIn(SESSION, self.held)

    # Guards: a close never reading my line in another company's AI, its record naming no transcript. Grok dates its
    # answer at my line's own time.
    def test_a_line_of_mine_in_an_outside_ai_holds_its_close_until_answered(self):
        for ai, answered in (("codex-1", "13:52"), ("gemini-1", "13:52"), ("grok", "13:50")):
            with self.subTest(ai):
                self.fresh()
                self.reported()
                talk = self.held[SESSION]["transcript"]
                self.talk(SESSION, [typed("13:50", "Also rename the flag, please.", 3)])
                self.held[SESSION].update(ai=ai, transcript="")
                with patch.object(outside_talk, "path", return_value=talk):
                    out, code = self.close()
                    self.assertEqual(code, 1, out)
                    self.assertIn("I typed into it at 13:50", out)
                    with open(talk, "a") as f:
                        f.write(json.dumps(said(answered, "Renamed.", 3)) + "\n")
                    out, code = self.close()
                self.assertEqual(code, 0, out)
                self.assertNotIn(SESSION, self.held)
        # A skill a button of mine asks for, in words there, is a command, as its slash is in Claude's.
        self.fresh()
        self.reported()
        talk = self.held[SESSION]["transcript"]
        self.held[SESSION].update(ai="codex-1", transcript="")
        line = panes.spoken("/session-report", SESSION)
        self.assertEqual(line, "Run the skill session-report.")
        with open(talk, "a") as f:
            f.write(json.dumps(typed("13:50", line, 3)) + "\n")
        with patch.object(outside_talk, "path", return_value=talk):
            out, code = self.close()
        self.assertEqual(code, 0, out)

    # Guards: a close refused over a seat's own launch line, and its team still for hours.
    def test_a_refusal_keeps_the_work_and_names_its_route_only_when_no_word_of_mine_is_owed(self):
        self.reported()
        self.talk(SESSION, [typed("13:50", "Read your mission, E3.", 3)])
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn("I typed into it at 13:50", out)
        self.assertIn(f"No word of mine → `/9-stop {SESSION}` ends it", out)
        self.assertTrue(os.path.isfile(os.path.join(self.kept(), "report.md")))
        self.assertIn(SESSION, self.held)
        # A refusal I am owed names no route.
        self.fresh()
        self.reported()
        self.talk(SESSION, [typed("13:50", "Read your mission, E3.", 3)])
        self.state.update(kind="asking", move="Ruling: keep the name `close`.")
        self.assertNotIn("/9-stop", self.close()[0])
        # A refusal with no report names no route; one mission-close.py wrote in the closer's folder does.
        self.fresh()
        self.talk(SESSION, [typed("13:50", "Read your mission, E3.", 3)])
        self.assertNotIn("/9-stop", self.close()[0])
        self.put(os.path.relpath(os.path.join(self.kept(), "report.md"), registry.WORK), "# E3\n")
        self.assertIn("/9-stop", self.close()[0])

    # Guards: a session's report and conversation lost when its close stops it; a close copying every file by
    # habit, or keeping a file its closer named with no reason; a session stopped before it wrote its report,
    # the close no longer asking first; the report and conversation of a session already gone or stopped, lost
    # at its close.
    def test_close_asks_no_report_and_keeps_the_conversation_then_stops(self):
        # A hold on its files is the closer's to read: nothing stops.
        self.ship = ("Nothing was saved.\nLint is red.", True)
        out, code = self.close()
        self.assertEqual((code, self.typed), (1, []), out)
        self.assertIn("its files are not all saved. Nothing closed.", out)
        self.assertIn("Lint is red.", out)
        self.ship = ("1 path successfully committed to work.", False)
        self.assertEqual((self.close(dry=True)[1], self.typed, os.path.exists(self.kept())), (0, [], False))
        # A report nobody reads costs a turn. No report written: it
        # keeps the conversation alone, and stops.
        out, code = self.close()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.typed, [(f"pane-{SESSION}", tool.STOP)])
        self.assertEqual(os.listdir(self.kept()), [f"transcript-{SESSION}.md"])
        self.fresh()
        self.reported()
        out, code = self.close()
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.isfile(os.path.join(self.kept(), "report.md")), out)
        with open(os.path.join(self.kept(), f"transcript-{SESSION}.md")) as f:
            self.assertIn("Read your mission, E3.", f.read())
        self.assertEqual(self.typed, [(f"pane-{SESSION}", tool.STOP)])
        self.assertNotIn(SESSION, self.held)
        self.assertNotIn(SESSION, tool.successor.taken(DRIVER))
        self.assertIn("stopped", out)
        # It keeps only what its closer names, with its reason.
        self.fresh()
        self.reported()
        self.put(f"{SESSION}/notes/plan.md", "x")
        self.put(f"{SESSION}/lessons.md", "x")
        out, code = self.close(more=["lessons.md"])
        self.assertEqual((code, out.strip()), (1, f"Refused {SESSION}: `lessons.md` names no reason. Nothing closed."))
        self.assertEqual(self.typed, [])
        out, code = self.close(more=["lessons.md: Handover: 31 resumes from it"])
        self.assertEqual(code, 0, out)
        self.assertEqual(sorted(os.listdir(self.kept())), ["kept.md", "lessons.md", "report.md",
                                                           f"transcript-{SESSION}.md"])
        # A stopped session keeps its conversation.
        self.fresh()
        self.reported()
        os.remove(os.path.join(registry.folder(SESSION), "report.md"))
        rec = self.held.pop(SESSION)
        with patch.object(tool.transcripts, "find", return_value=(rec["transcript"], rec["title"])):
            out, code = self.close()
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.isfile(os.path.join(self.kept(), f"transcript-{SESSION}.md")))
        self.assertIn("stopped already", out)
        self.assertEqual(self.typed, [])

    # Guards: the seat of a session whose process ended with no stop, kept for good however often its lead closed it;
    # a live session's seat ended because no Claude record was published.
    def test_closing_a_gone_session_saves_and_keeps_its_work_then_ends_its_seat(self):
        self.reported()
        self.held[SESSION]["pane"] = "pane-30"
        self.state = {"kind": "gone", "at": None, "reset": 0, "move": ""}
        order = []
        end = registry.end

        def ended(nn: str, sid: str) -> tuple:
            order.append(("end", nn, os.path.isfile(os.path.join(self.kept(), "report.md"))))
            return end(nn, sid)

        def saved(nn: str) -> tuple:
            order.append(("saved", nn))
            return "Nothing was saved.\nLint is red.", True

        # The real end runs on the made-up folder; only this Mac's ports, pages and panes are stubbed.
        with patch.object(registry, "end", side_effect=ended), patch.object(tool.successor, "saved", side_effect=saved), \
                patch.object(registry.ports, "sweep", return_value=[]), patch.object(serve, "forget"), \
                patch.object(iterm, "browsers", return_value=[]), patch.object(iterm, "close") as shut:
            out, code = self.close()
        self.assertEqual(code, 0, out)
        self.assertFalse(os.path.exists(registry.folder(SESSION)), out)
        self.assertTrue(registry.buried(f"sid-{SESSION}"))
        # Nobody is left to fix a red file: it ends, and says what stays unsaved.
        self.assertEqual(order, [("saved", SESSION), ("end", SESSION, True)])
        self.assertIn("Lint is red.", out)
        self.assertTrue(os.path.isfile(os.path.join(self.kept(), f"transcript-{SESSION}.md")))
        self.assertNotIn(SESSION, tool.successor.taken(DRIVER))
        shut.assert_called_once_with("pane-30")
        self.assertEqual(self.typed, [])
        self.fresh()
        self.state = {"kind": "gone", "at": None, "reset": 0, "move": ""}
        with patch.object(registry, "pid_of", return_value=4242), patch.object(registry, "end") as end:
            out, code = self.close()
        self.assertEqual(code, 1, out)
        end.assert_not_called()

    # ---- an item moved to chat, answered through its closer -----------------

    def moved(self) -> None:
        """Wave 1 sent at 13:40, its item 1 moved to chat."""
        self.put(f"{SESSION}/waves/wave-1.md",
                 "# Wave 1\n\nsent: yes\nclosed: yes\n\n## 1 · Which name\n\nquestion: Which?\n"
                 f"feedback: {page.tool('clarify-page').MOVED}\n")
        self.talk(SESSION, [typed("13:40", "/clarify-items", 2), said("13:41", "Folded.", 2)])

    def carried(self, hh_mm: str, line: str, n: int) -> None:
        """The closer types LINE into the session's pane at HH:MM, and the session takes it."""
        self.talk(DRIVER, [said(hh_mm, "Typing.", n,
                                f"python3 .claude/tools/panes.py say --to {SESSION} --line '{line}'")])
        self.talk(SESSION, [typed(hh_mm, line, n + 10), said(hh_mm, "Taken.", n + 10)])

    # Guards: a closer's line sharing its command with a heredoc read as mine, refusing the close; another
    # session's loop typing one line into two seats; lines typed through say.py; a line a session typed that
    # is neither the closer nor driven by it, read as mine.
    # No turn answers a line here: an answered line of mine holds nothing, so only whose line it is decides.
    @patch.object(tool, "turned", lambda nn, at: False)
    def test_close_never_reads_its_closers_or_another_sessions_line_as_mine(self):
        line = "Fold in the answer, then write your report."
        say = f'python3 .claude/tools/panes.py say --to {SESSION} --line "{line}"'
        note = "cat > /tmp/answer.md <<'EOF'\nThe closer's answer.\nEOF"
        for where, command in {"before": f"{note}\n{say}", "after": f"{say} && {note}"}.items():
            with self.subTest(where):
                self.setUp()
                self.reported()
                self.talk(DRIVER, [said("14:30", "Typing.", 1, command)])
                self.talk(SESSION, [typed("14:30", line, 11), said("14:31", "Done.", 11)])
                out, code = self.close()
                self.assertEqual(code, 0, out)
                self.assertNotIn(SESSION, self.held)
        # The heredoc's apostrophe paired with the one in the line's own "'s": the shell reading held,
        # its say swallowed inside one quoted word. The command is a real one, word for word.
        self.fresh()
        line = ("Session 20's wave 21 is agreed, appended to .claude/state/sessions/20/hunt/agreed/agenda.md "
                "under 'Wave 21'. Land items 74 and 75 before 22:30, the same way. Item 73 is not yours: "
                "agenda-triage retires after tonight, so change in it only what 74 and 75 name. "
                "Add one Run line per item, and report again.")
        self.seat("20", "hunt-team", [said("19:50", "Typing.", 1, AT_1950)])
        self.seat("26", "agenda-rules", [typed("19:40", "Read your mission, F3.", 1),
                                         typed("19:50", line, 2), said("19:51", "Done.", 2)])
        self.put("20/driving.json", {"26": {"topic": "", "taken": "2026-11-22T19:45:00", "title": "26-agenda-rules",
                                            "session": "sid-26", "bookmark": ""}})
        self.put("26/report.md", "# F3 · read to 2026-11-22T19:52:00\n")
        out, code = self.close("26", "20")
        self.assertEqual(code, 0, out)
        self.assertNotIn("26", self.held)
        # Its closer's loop.
        self.fresh()
        line = "Two thoughts of session 05's, my plan's writer, for you to weigh on my renaming ruling."
        self.reported()
        self.seat("06", "rework", [])
        self.talk(DRIVER, [said("14:00", "Typing.", 1, f'T="{line}"; for s in 06 {SESSION}; do python3 '
                                                       '.claude/tools/panes.py say --to $s --line "$T"; done')])
        self.says(DRIVER, line, "06", SESSION)
        self.arrived(line)
        out, code = self.close()
        self.assertEqual(code, 0, out)
        self.assertNotIn(SESSION, self.held)
        # Its closer's script.
        self.fresh()
        line = "Two small changes of mine, agreed on session 01's wave 6. One: a seat takes three hand-overs."
        self.reported()
        self.talk(DRIVER, [said("14:00", "Typing.", 1, "python3 .claude/state/sessions/01/say.py "
                                                       f"{SESSION} .claude/state/sessions/01/night-07.txt")])
        self.says(DRIVER, line, SESSION)
        self.arrived(line)
        out, code = self.close()
        self.assertEqual(code, 0, out)
        self.assertNotIn(SESSION, self.held)
        # Another session's line.
        self.fresh()
        self.reported()
        self.seat("12", "neighbour", [])
        self.says("12", "Session 12's fix landed; carry on.", SESSION)
        self.arrived("Session 12's fix landed; carry on.")
        out, code = self.close()
        self.assertEqual(code, 0, out)
        self.assertNotIn(SESSION, self.held)

    # Guards: my push watcher's note in finished sessions made each close ask my yes; my timer's late-run
    # line made a checked mission's close read that I still spoke to it; seats refused over their own launch
    # line, their records naming no launcher.
    def test_close_never_reads_my_watchers_timers_or_a_launch_line_as_mine(self):
        """A close refused after my push watcher typed into the session and it answered that note."""
        note = ("My push watcher reports on f6a7b8c9, session 04's push: GitHub's checks failed: Types. "
                "Each is in a file you wrote: read-looks.ts.")
        self.reported()
        self.talk(SESSION, [typed("13:50", note, 3)])
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn("my push watcher typed into it at 13:50, and no turn of its ended since", out)
        self.assertIn(SESSION, self.held)
        self.talk(SESSION, [said("13:52", "Already fixed here.\n\nYour move: Wait: session 09 checks E3.", 3)])
        out, code = self.close()
        self.assertEqual(code, 0, out)
        self.assertIn((f"pane-{SESSION}", tool.STOP), self.typed)
        # The stall alarm's line, and the one it typed before its name.
        late = tool.stall_alarm.late_line("Proof", tool.stall_alarm.epoch("2026-11-22T13:00:00"), "5 min")
        for line in (late, "Stall alarm: Waiting on each other. Session 22 waits on you since 13:40.",
                     "My timer: session 22 waits on you since 13:40."):
            with self.subTest(line):
                self.setUp()
                self.reported()
                self.talk(SESSION, [typed("13:50", line, 3),
                                    said("13:52", "Read.\n\nYour move: Wait: session 09 checks E3.", 3)])
                out, code = self.close()
                self.assertEqual(code, 0, out)
                self.assertNotIn(SESSION, self.held)
        # A launch line, its record naming no launcher.
        self.fresh()
        self.launched_bare(self.LAUNCH)
        out, code = self.close(by="10")
        self.assertEqual(code, 0, out)
        self.assertNotIn(SESSION, self.held)

    # ---- a line no hand of mine typed ---------------------------------------

    def in_seconds(self, n: int) -> str:
        """A record's timestamp n seconds from now: a line typed through panes.py is kept at the real time."""
        import datetime
        at = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(seconds=n)
        return at.strftime("%Y-%m-%dT%H:%M:%S.000Z")

    def arrived(self, line: str, seconds: int = 1, nn: str = SESSION) -> None:
        """LINE reaches session NN's transcript as a typed prompt, and its turn ends."""
        heard, done = typed("13:00", line, 40 + seconds), said("13:00", "Done.", 40 + seconds)
        heard["timestamp"], done["timestamp"] = self.in_seconds(seconds), self.in_seconds(seconds)
        self.talk(nn, [heard, done])

    def says(self, by: str, line: str, *to: str) -> None:
        """Seat BY's shell runs panes.py say once per reader, as a loop does; "" is no session's shell."""
        # BY's transcript shows neither the number nor the words beside say.
        spec = importlib.util.spec_from_file_location("panes_tool_close_test", os.path.join(HERE, "panes.py"))
        cli = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cli)
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_SESSION_ID"}
        env.update({"CLAUDE_CODE_SESSION_ID": f"sid-{by}"} if by else {})
        for n in to:
            with patch.object(panes, "anchor", side_effect=lambda t: f"pane-{int(t):02d}"), \
                    patch.object(panes, "ids", return_value=None), patch.dict(os.environ, env, clear=True), \
                    patch.object(sys, "argv", ["panes.py", "say", "--to", n, "--line", line]), \
                    contextlib.redirect_stdout(io.StringIO()):
                cli.main()

    def launched_bare(self, line: str) -> None:
        """The made-up session is mission P3 of its lead's plan, no launcher named, its launch line typed after the take."""
        self.planned("10")
        self.put("10/stages.json", {"stages": [{"name": "Stage A", "missions": [
            {"id": "P3", "name": "drive chain", "session": SESSION, "title": f"{SESSION}-a1-drive-chain",
             "file": ".claude/state/sessions/10/missions/P3-drive-chain.md"}]}]})
        self.put("10/driving.json", {SESSION: {"topic": "", "taken": TAKEN, "title": f"{SESSION}-a1-drive-chain",
                                               "session": f"sid-{SESSION}", "bookmark": ""}})
        self.talk(SESSION, [typed("13:01", line, 1),
                            said("13:30", "Done.\n\nYour move: Action: stop this session.", 1)], fresh=True)

    LAUNCH = "Read your mission file whole, .claude/state/sessions/10/missions/P3-drive-chain.md, then do what it says."

    # Guards: my own words to a session lost beside any line no hand of mine typed, or a line of mine counted as
    # nothing: an automatic line counted as the answer to an item I moved to chat; my words behind my push
    # watcher's note or beside my timer's line; my own first line, or words beside the launch line, taken for the
    # launch's; my own words lost behind a session's line, or taken for one, typed from a pane, 1100 or my own
    # shell; a line kept for one session's say hiding my own typing of the same words; an earlier line of mine
    # taken for a session's; a first line nobody kept as a launch's; a prototype's picks before the lock-in, or
    # words after it.
    @patch.object(tool, "turned", lambda nn, at: False)
    def test_close_still_refuses_my_own_words_beside_any_other_line(self):
        self.reported()
        self.moved()
        self.carried("14:30", "/session-report", 1)
        self.carried("14:31", "/clarify-items", 2)
        self.carried("14:32", warm.LINE, 3)
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn("moved to chat", out)
        self.assertIn(SESSION, self.held)
        # Typed before my push watcher's note.
        self.fresh()
        self.reported()
        self.talk(SESSION, [typed("13:45", "Also rename the flag, please.", 3), said("13:46", "Renamed.", 3),
                            typed("13:50", "My push watcher reports on f6a7b8c9, your push: GitHub's checks failed.", 4),
                            said("13:52", "Weighed.", 4)])
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn("I typed into it at 13:45", out)
        # Beside the stall alarm's line.
        mine, timers = "Also rename the flag, please.", "Stall alarm: Waiting on each other. Session 22 waits on you since 13:40."
        for first, then in ((mine, timers), (timers, mine)):
            with self.subTest(first):
                self.setUp()
                self.reported()
                self.talk(SESSION, [typed("13:45", first, 3), said("13:46", "Read.", 3),
                                    typed("13:50", then, 4), said("13:52", "Done.", 4)])
                out, code = self.close()
                self.assertEqual(code, 1, out)
                self.assertIn(f"I typed into it at {'13:45' if first == mine else '13:50'}", out)
                self.assertIn(SESSION, self.held)
        # Beside a launch line.
        for mine_at, lines in (("13:01", ["Rename the flag first, please."]),
                               ("13:01", [self.LAUNCH + " Also rename the flag."]),
                               ("13:40", [self.LAUNCH, "Also rename the flag."])):
            with self.subTest(lines):
                self.setUp()
                self.launched_bare(lines[0])
                if lines[1:]:
                    self.talk(SESSION, [typed("13:40", lines[1], 3), said("13:41", "Renamed.", 3)])
                out, code = self.close(by="10")
                self.assertEqual(code, 1, out)
                self.assertIn(f"I typed into it at {mine_at}", out)
                self.assertIn(SESSION, self.held)
        # Beside a session's line, typed from a pane, 1100 or my own shell.
        theirs, mine = "Session 12's fix landed; carry on.", "Also rename the flag, please."
        for case in ("before", "after", "my shell"):
            with self.subTest(case):
                self.setUp()
                self.reported()
                self.seat("12", "neighbour", [])
                self.says("12", theirs, SESSION)
                if case == "my shell":
                    self.says("", mine, SESSION)
                if case == "after":
                    self.arrived(theirs, 1)
                    self.arrived(mine, 2)
                else:
                    self.arrived(mine, 1)
                    self.arrived(theirs, 2)
                out, code = self.close()
                self.assertEqual(code, 1, out)
                self.assertIn(f'"{mine}"', out)
                self.assertIn(SESSION, self.held)
        # The same words typed again by me.
        self.fresh()
        self.reported()
        self.seat("12", "neighbour", [])
        self.says("12", "Go on.", SESSION)
        self.arrived("Go on.", 1)
        self.arrived("Go on.", 2)
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn('"Go on."', out)
        # My line typed before a session typed the same.
        self.fresh()
        self.reported()
        self.talk(SESSION, [typed("13:50", "Go on.", 3), said("13:51", "Going.", 3)])
        self.seat("12", "neighbour", [])
        self.says("12", "Go on.", SESSION)
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn("I typed into it at 13:50", out)
        # A first line no launch kept still holds: it is mine.
        self.fresh()
        self.launched("12")
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn("I typed into it at 13:00", out)
        # My picks before the lock-in is marked.
        self.fresh()
        self.prototyped(" ")
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn("I typed into it at 13:50", out)
        # My own words after a marked lock-in.
        self.fresh()
        self.prototyped("x")
        self.talk(SESSION, [typed("14:00", "Also keep the old one.", 4), said("14:01", "Kept.", 4)])
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn("I typed into it at 14:00", out)

    # Guards: ending a session another seat drives; a lead's checked mission refused at its close
    # while its drive was off; a seat closing another lead's mission, its plan naming it no more than a drive does
    def test_close_takes_only_a_session_the_closer_drives_or_plans(self):
        self.reported()
        self.seat("10", "other-driver", [])
        out, code = self.close(by="10")
        self.assertEqual(code, 1, out)
        self.assertIn("does not drive", out)
        self.assertEqual(self.typed, [])
        # A mission of the closer's own plan, its drive off.
        self.fresh()
        self.planned("10")
        out, code = self.close(by="10")
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.isfile(os.path.join(registry.folder("10"), "reports", "A1", "report.md")), out)
        self.assertEqual(self.typed, [(f"pane-{SESSION}", tool.STOP)])
        self.assertNotIn(SESSION, self.held)
        # A mission of another seat's plan.
        self.fresh()
        self.planned("10")
        self.seat("12", "other-lead", [])
        out, code = self.close(by="12")
        self.assertEqual(code, 1, out)
        self.assertIn("does not drive", out)
        self.assertEqual(self.typed, [])

    # Guards: a session's test panes left running once their close was refused, as not driven by it;
    # a pane launched with no purpose driven by its launcher
    def test_a_pane_launched_to_test_is_driven_by_its_launcher_listed_by_its_stop_and_closed_by_it(self):
        self.launched(DRIVER)
        os.remove(os.path.join(registry.folder(DRIVER), tool.successor.FILE))
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn("does not drive", out)
        self.assertEqual(tool.successor.launched(DRIVER), [])
        self.assertEqual(tool.successor.take(DRIVER, [SESSION], launched="test"), [])
        self.assertEqual(tool.successor.launched(DRIVER), [SESSION])
        out, code = self.close()
        self.assertEqual(code, 0, out)
        self.assertEqual(self.typed, [(f"pane-{SESSION}", tool.STOP)])
        self.assertEqual(tool.successor.launched(DRIVER), [])

    def planned(self, lead: str) -> None:
        """The made-up session is mission A1 of LEAD's plan, no drive of it running: no drive.json."""
        self.seat(lead, "lead", [])
        self.held[SESSION]["title"] = f"{SESSION}-a1-drive-chain"
        self.put(f"{lead}/stages.json", {"stages": [{"name": "Stage A", "missions": [
            {"id": "A1", "name": "drive chain", "session": SESSION, "title": f"{SESSION}-a1-drive-chain"}]}]})
        self.reported()

    def launched(self, by: str) -> None:
        """The made-up session launched by BY, its launch message landing in the second the drive took it."""
        self.seat(SESSION, "helper", [typed("13:00", "I want every open question sorted in two piles.", 1),
                                      said("13:30", "Done.\n\nYour move: Action: stop this session.", 1)])
        self.held[SESSION].update(ties.tie(by, self.held))
        self.reported()

    def prototyped(self, mark: str) -> None:
        """The made-up session works a thinker's prototype mission, my picks typed by Send, its objective MARK."""
        at = ".claude/state/sessions/10/extra/missions"
        self.put("10/extra/missions/E9-objectives.md",
                 f"# E9 — a look · objectives\n\n- [{mark}] I locked a version in.\n"
                 "  Yours: my lock-in, in this session's prototype rounds on 1100\n")
        self.seat(SESSION, "e9-a-look", [
            typed("12:55", f"Read your mission, {at}/E9-a-look.md, whole, and its objectives beside it.", 1),
            said("13:30", "Round one.\n\nYour move: Answer: pick on 1100.", 1),
            typed("13:40", "g1/v2 — make it denser", 2), said("13:45", "Round two.", 2),
            typed("13:50", "g2/v1 — I lock it in; this is my lock-in", 3), said("13:55", "Locked in.", 3)])
        self.reported()


LEAD, MISSION, OTHER = "30", "31", "22"


class TakeTest(unittest.TestCase):
    """A custom drive takes my latest words in the taker's conversation, naming the session by its number."""

    put, seat, talk, fresh = CloseTest.put, CloseTest.seat, CloseTest.talk, CloseTest.fresh

    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        work = os.path.join(self.root.name, ".claude", "state", "sessions")
        os.makedirs(work)
        self.held = {}
        for p in (patch.object(registry, "ROOT", self.root.name), patch.object(registry, "WORK", work),
                  patch.object(registry, "entries", side_effect=lambda: dict(self.held)),
                  patch.object(registry, "claude_records", return_value={})):
            p.start()
            self.addCleanup(p.stop)
        self.seat(LEAD, "agenda-team", [])
        self.seat(OTHER, "docs-fix", [typed("13:00", "Fix the docs.", 1)])
        self.held[OTHER].update(ties.tie("07", self.held))

    def take(self, *numbers: str, topic: str = "") -> tuple:
        argv = ["successor.py", "take", LEAD, *numbers] + (["--topic", topic] if topic else [])
        out, code = io.StringIO(), 0
        with contextlib.redirect_stdout(out), patch.object(sys, "argv", argv):
            try:
                tool.main()
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else (print(e.code) or 1)
        return out.getvalue(), code

    def said(self, *words: str, hh_mm: str = "14:00") -> None:
        """My words typed into the lead's pane, the last its latest."""
        self.talk(LEAD, [r for i, w in enumerate(words, 1)
                         for r in (typed(hh_mm, w, i), said(hh_mm, "Noted.", i))])

    def driven(self) -> dict:
        return tool.successor.taken(LEAD)

    # Guards: a release refused until I typed a fixed stop sentence word for word.
    def test_my_own_words_quoted_let_a_full_drive_go(self):
        self.said("Drive session 22.")
        with patch.object(tool.successor.time, "strftime", return_value="2026-11-22T14:30:00"):
            out, code = self.take(OTHER)
        self.assertEqual(code, 0, out)
        self.said("Drive session 22.", "Stop driving it yourself, right now.", hh_mm="15:00")
        self.assertEqual(tool.successor.letgo(LEAD, OTHER), "")
        self.assertEqual(tool.successor.letgo(LEAD, OTHER, quote="stop driving it yourself"), "your words")
        self.assertEqual(tool.successor.letgo(LEAD, OTHER, quote="words I never typed"), "")

    # ---- a custom drive -----------------------------------------------------

    def refused(self, out: str, code: int, why: str) -> None:
        self.assertEqual(code, 1, out)
        self.assertIn(f"Refused {OTHER}: {why}", out)
        self.assertEqual(len(out.strip().splitlines()), 1, out)
        self.assertNotIn(OTHER, self.driven())

    # Guards: a drive refused until I typed words a parser accepted; a drive taken over another
    # seat's, or over a session I spoke to myself since.
    def test_a_drive_is_refused_only_when_another_seat_drives_it_or_i_spoke_to_it_since(self):
        # No words of mine at all: taken.
        out, code = self.take(OTHER, topic="the docs")
        self.assertEqual(code, 0, out)
        self.assertIn(OTHER, self.driven())
        # Another seat drives it: refused.
        self.fresh()
        self.seat("41", "docs-lead", [])
        tool.successor.take("41", [OTHER], "")
        out, code = self.take(OTHER)
        self.assertEqual(code, 1, out)
        self.assertIn(f"Refused {OTHER}: session 41 drives it.", out)
        # I spoke to it since my latest words to this seat: refused, whoever launched it.
        self.fresh()
        self.held[OTHER].update(ties.tie(LEAD, self.held))
        self.said("Thanks.", hh_mm="13:30")
        self.talk(OTHER, [typed("14:00", "Make the steps even, please.", 2)])
        self.refused(*self.take(OTHER), "I spoke to session 22 myself since")
        # My words to this seat since then hand it back, whatever they say.
        self.said("Thanks.", hh_mm="14:30")
        self.assertEqual(self.take(OTHER)[1], 0)

    # Bug: 24 December, I went to sleep, and no lead was driven: my last words to each held its drive back.
    def test_my_goodnight_hands_my_advisor_a_lead_i_spoke_to_until_my_night_ends(self):
        self.held[LEAD]["title"], self.held[OTHER]["title"] = f"{LEAD}-advisor", f"{OTHER}-behaviour-lead"
        self.said("Thanks.", hh_mm="13:30")
        self.talk(OTHER, [typed("14:00", "Make the steps even, please.", 2)])
        kept = {"said": "Goodnight.", "at": "2026-11-22T23:00:00"}
        with patch.object(registry, "claude_records", return_value={f"sid-{n}": {"pid": 1} for n in self.held}):
            self.refused(*self.take(OTHER), "I spoke to session 22 myself since")
            with patch.object(tool.night, "goodnight", return_value=kept):
                self.assertEqual(self.take(OTHER)[1], 0)
                self.assertTrue(self.driven()[OTHER]["order"])
                self.assertEqual(tool.successor.letgo(LEAD, OTHER), "")
            self.assertEqual(tool.successor.letgo(LEAD, OTHER), "my night ended")
            # Driven on one topic by day, it is driven in full by night, and on that topic again after.
            tool.successor.release(LEAD, [OTHER])
            self.assertNotIn(OTHER, self.driven())
            tool.successor.take(LEAD, [OTHER], "the docs")
            with patch.object(tool.night, "goodnight", return_value=kept):
                self.assertEqual(self.take(OTHER)[1], 0)
                self.assertEqual((self.driven()[OTHER]["topic"], self.driven()[OTHER]["order"]), ("", True))
            self.assertEqual(tool.successor.letgo(LEAD, OTHER), "my night ended")
            tool.successor.release(LEAD, [OTHER])
            self.assertEqual((self.driven()[OTHER]["topic"], self.driven()[OTHER]["order"]), ("the docs", False))

    # ---- a take and the seat's one wait ---------------------------------------

    def chained(self) -> None:
        """Mission 31, launched by lead 30, its drive in the lead's chain."""
        self.seat(MISSION, "agenda-rules", [typed("13:00", "Read your mission, A1.", 1)])
        self.held[MISSION].update(ties.tie(LEAD, self.held))

    def take_beside(self, *commands: str) -> tuple:
        """take 30 31, while lead 30's Claude, pid 130, runs COMMANDS as its own background shells."""
        live = {"sid-30": {"pid": 130, "status": "idle"}}
        procs = [(140, 130, "/bin/zsh -c snapshot")] + [(150 + i, 140, c) for i, c in enumerate(commands)]
        with patch.object(registry, "claude_records", return_value=live), \
                patch.object(tool.wake, "table", return_value=procs):
            return self.take(MISSION)

    # Guards: a take, then no wait armed, and the session sat unwatched.
    def test_a_take_joins_the_seats_one_wait_or_says_it_arms_itself(self):
        arms = "Your one wait arms itself as your turn ends. Arm nothing."
        self.chained()
        out, code = self.take_beside()
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines()[-1], arms)
        # A take beside the running wait joins it.
        self.fresh()
        self.chained()
        out, code = self.take_beside("python3 .claude/tools/transcript.py wait --awake")
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines()[-1], "Your one wait runs: it hears session 31 now. Arm nothing.")
        self.assertIn(MISSION, tool.successor.watching(LEAD))
        # A wait naming sessions, or one for helpers, never covers a take.
        self.fresh()
        self.chained()
        out, _ = self.take_beside("python3 .claude/tools/transcript.py wait 22 --since 2026-11-22T13:00:00")
        self.assertEqual(out.splitlines()[-1], arms)
        self.fresh()
        self.chained()
        out, _ = self.take_beside("python3 .claude/tools/transcript.py wait /x/a-results.md /x/b-results.md --all --awake")
        self.assertEqual(out.splitlines()[-1], arms)

    # Guards: a driver armed its wait again on a lead whose plan had ended.
    def test_due_closes_an_ended_plan_before_any_wait(self):
        self.chained()
        self.take(MISSION)
        out = io.StringIO()
        with patch.object(tool.drive, "state", side_effect=lambda n: "ended" if n == MISSION else ""), \
                patch.object(tool.successor, "due", return_value=(20, 60, False)), \
                patch.object(tool.finish, "read", return_value=finish.found("done", "2026-11-22T14:00:00")), \
                patch.object(sys, "argv", ["successor.py", "due", LEAD, MISSION]), contextlib.redirect_stdout(out):
            tool.main()
        self.assertEqual(out.getvalue().splitlines()[0],
                         "Close 31: its plan ended. Close it now, before any wait: "
                         "`python3 .claude/tools/successor.py close 31 --by 30`.")

    # Bug: a second handover value, kept from me, handed driven seats over sooner than the one System shows.
    def test_every_seat_hands_over_at_systems_one_value(self):
        successor, context = tool.successor, tool.successor.context
        self.held = {nn: {"number": nn, "title": f"{nn}-test", "session_id": f"s{nn}"} for nn in ("05", "20", "22", "31", "40")}
        for nn, rec in self.held.items():
            self.put(f"{nn}/record.json", rec)
        self.put("20/stages.json", {"stages": [{"name": "A", "missions": [
            {"id": "AA", "session": "22", "title": "22-test"}]}]})
        self.put("20/drive.json", {"state": "running", "drive": "plan", "taken": TAKEN})
        for mm, nn, topic in (("05", "20", ""), ("40", "31", "its start")):
            self.put(f"{mm}/driving.json", {nn: {"topic": topic, "taken": TAKEN, "session": f"s{nn}"}})
        for system in (70, 40):
            with patch.object(context, "threshold", return_value=system), patch.object(context, "percent", return_value=52):
                self.assertEqual({nn: successor.due(nn) for nn in self.held},
                                 dict.fromkeys(self.held, (52, system, system == 40)))
        # Nothing set on System yet: 60, my own number.
        with patch.object(context, "FILE", "/nowhere/threshold.json"):
            self.assertEqual(context.threshold(), 60)

    # Guards: audit 04: a following advisor past its threshold was sent to session-handover, which refuses advisors.
    def test_due_sends_an_advisor_past_its_threshold_to_a_fresh_advisor(self):
        def last(title: str) -> str:
            out = io.StringIO()
            with patch.object(tool.successor, "due", return_value=(74, 70, True)), \
                    patch.object(tool.successor, "driven", return_value=""), \
                    patch.object(tool.registry, "entries", return_value={LEAD: {"title": title}}), \
                    patch.object(sys, "argv", ["successor.py", "due", LEAD]), contextlib.redirect_stdout(out):
                tool.main()
            return out.getvalue().splitlines()[-1]

        self.assertEqual(last(f"{LEAD}-advisor"), "Fresh advisor: 74%, past 70%.")
        self.assertEqual(last(f"{LEAD}-protocol-audit-team"), "Hand over: 74%, past 70%.")


if __name__ == "__main__":
    unittest.main()
