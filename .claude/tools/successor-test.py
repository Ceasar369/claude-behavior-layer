#!/usr/bin/env python3
"""Check successor.py's close, a driver's close of a session it drives, and
its take's check of my word, on a made-up sessions folder of its own,
never a real seat or pane."""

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
import page  # noqa: E402
import panes  # noqa: E402
import registry  # noqa: E402
import warm  # noqa: E402

spec = importlib.util.spec_from_file_location("successor_tool_test", os.path.join(HERE, "successor.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

DRIVER, SESSION = "09", "30"
TAKEN = "2026-11-22T13:00:00"

# Session 20's command at 19:50 on 30 November, from its transcript, word for word.
AT_1950 = r'''python3 .claude/tools/clarify-page.py close 20 && cat >> .claude/state/sessions/20/hunt/agreed/agenda.md <<'EOF'

## Wave 21, items 73 to 75, all agreed

- 73 · `agenda-triage` and `protocol-triaging-the-agenda.md` retire, after tonight's build, through F3. `6-agenda` drops its route; `.claude/tools/export.py` drops its line. Git keeps both.
- 74 · Agenda's duplicates keep one home each: the triage protocol over `agenda-triage`, twice; the README over the triage protocol, and over the agenda protocol; `6-agenda` and `agenda-write` both stay.
- 75 · Every row of `hunt/findings/agenda.md`'s "Wrongly written" is fixed. Three of its quotes drifted lines: read each line again first.
EOF
echo "- Wave 21, item 73: retire \`agenda-triage\` and \`protocol-triaging-the-agenda.md\`; \`6-agenda\` drops its route; \`.claude/tools/export.py\` drops its line." >> .claude/state/sessions/20/missions/F3-process-rules.md
python3 .claude/tools/panes.py say --to 26 --line "Session 20's wave 21 is agreed, appended to .claude/state/sessions/20/hunt/agreed/agenda.md under 'Wave 21'. Land items 74 and 75 before 22:30, the same way. Item 73 is not yours: agenda-triage retires after tonight, so change in it only what 74 and 75 name. Add one Run line per item, and report again."; python3 - <<'EOF'
t=open(".claude/state/sessions/20/hunt/findings/walking.md").read()
s=t[t.index("## Scattered"):t.index("## Wrongly written")]
for l in s.splitlines():
    if l.startswith("| ") and "---" not in l and "Way" not in l[:8] and "The one" not in l[:10]:
        c=[x.strip() for x in l.split("|")[1:-1]]
        if len(c)>=5: print("WAY:",c[0][:70],"\nRULE:",c[2][:330],"\nCASES:",c[3][:380],"\nDEF:",c[4][:220],"\n")
EOF'''


def stamp(hh_mm: str) -> str:
    """A record's timestamp at HH:MM on 22 November, on this Mac's clock."""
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
        for p in (patch.object(registry, "ROOT", self.root.name), patch.object(registry, "WORK", work),
                  patch.object(registry, "entries", side_effect=lambda: dict(self.held)),
                  patch.object(registry, "claude_records", return_value={}),
                  patch.object(finish, "read", side_effect=lambda n, since="": dict(self.state)),
                  patch.object(page, "typable", side_effect=lambda n, ok: (
                      ("", self.held[n], f"pane-{n}") if n in self.held else (f"There is no session {n}.", {}, ""))),
                  patch.object(panes, "say", side_effect=self.say),
                  patch.object(hear, "until", side_effect=lambda check, *a, **k: check())):
            p.start()
            self.addCleanup(p.stop)
        self.seat(DRIVER, "driver", [])
        self.seat(SESSION, "drive-chain", [typed("12:55", "Read your mission, E3.", 1),
                                           said("13:30", "Done.\n\nYour move: Action: stop this session.", 1)])
        self.put(f"{DRIVER}/driving.json", {SESSION: {"topic": "", "taken": TAKEN, "title": f"{SESSION}-drive-chain",
                                                      "session": f"sid-{SESSION}", "bookmark": ""}})

    def say(self, pane: str, line: str, *a, **k) -> bool:
        """A line typed into a pane. The stop ends its session: its record goes."""
        self.typed.append((pane, line))
        if line == tool.STOP:
            n = pane.removeprefix("pane-")
            self.held.pop(n, None)
            import shutil
            shutil.rmtree(registry.folder(n), ignore_errors=True)
        return True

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

    def close(self, nn: str = SESSION, by: str = DRIVER) -> tuple:
        out, code = io.StringIO(), 0
        with contextlib.redirect_stdout(out):
            try:
                tool.main_close(nn, by)
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else (print(e.code) or 1)
        return out.getvalue(), code

    def reported(self) -> None:
        self.put(f"{SESSION}/report.md", "# E3 · read to 2026-11-22T14:00:00\n")

    def kept(self) -> str:
        return os.path.join(registry.folder(DRIVER), "reports", f"{SESSION}-drive-chain")

    # Guards: ending a session that still waits on me, the close no longer refusing it
    def test_close_refuses_a_session_i_still_speak_to(self):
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
            "my own typing since": lambda: self.talk(
                SESSION, [typed("13:50", "Also rename the flag, please.", 3), said("13:52", "Renamed.", 3)]),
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
                out, code = self.close()
                self.assertEqual(code, 1, out)
                self.assertIn(f"Refused {SESSION}: I still speak to session {SESSION}", out)
                self.assertIn(named[why], out)
                self.assertEqual([t for t in self.typed if t[1] == tool.STOP], [], why)
                self.assertIn(SESSION, self.held, why)

    # Guards: 3 December, 02:44: a close refused over seat 33's own launch line, and team 30 still until 09:10.
    def test_a_refusal_over_a_typed_line_alone_keeps_the_work_and_names_its_route(self):
        self.reported()
        self.talk(SESSION, [typed("13:50", "Read your mission, E3.", 3), said("13:52", "Read.", 3)])
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn("I typed into it at 13:50", out)
        self.assertIn(f"No word of mine → `/reaper {SESSION}` ends it", out)
        self.assertTrue(os.path.isfile(os.path.join(self.kept(), "report.md")))
        self.assertIn(SESSION, self.held)

    def test_a_refusal_i_am_owed_names_no_route(self):
        self.reported()
        self.talk(SESSION, [typed("13:50", "Read your mission, E3.", 3), said("13:52", "Read.", 3)])
        self.state.update(kind="asking", move="Ruling: keep the name `close`.")
        self.assertNotIn("/reaper", self.close()[0])

    def test_a_refusal_with_no_report_names_no_route(self):
        self.talk(SESSION, [typed("13:50", "Read your mission, E3.", 3), said("13:52", "Read.", 3)])
        self.assertNotIn("/reaper", self.close()[0])

    # Guards: ending a session still working, blocked, capped, erring or full
    def test_close_refuses_a_session_still_working(self):
        self.reported()
        for kind in ("working", "blocked", "capped", "error", "full"):
            with self.subTest(kind):
                self.state = {"kind": kind, "at": None, "reset": 0, "move": ""}
                out, code = self.close()
                self.assertEqual(code, 1, out)
                self.assertIn("still", out)
                self.assertEqual(self.typed, [])
                self.assertIn(SESSION, self.held)

    # Guards: a session's report and conversation lost when its close stops it
    def test_close_keeps_the_report_and_the_conversation_then_stops(self):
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

    # Guards: ending a session whose item I moved to chat, an automatic line counted as the answer
    def test_close_counts_no_slash_command_as_an_answer(self):
        self.reported()
        self.moved()
        self.carried("14:30", tool.ASK, 1)
        self.carried("14:31", "/clarify-items", 2)
        self.carried("14:32", warm.LINE, 3)
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn("moved to chat", out)
        self.assertIn(SESSION, self.held)

    # Guards: S28, a closer's line sharing its command with a heredoc read as mine, refusing the close
    def test_close_reads_its_closers_line_beside_a_heredoc_as_its_own(self):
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

    # Guards: 30 November, session 20's close of 26 refused at 19:53: its own 19:50 line read as mine.
    def test_close_reads_its_closers_line_whose_apostrophe_pairs_with_a_heredocs(self):
        """The heredoc's apostrophe paired with the one in "Session 20's": the shell reading held,
        its say swallowed inside one quoted word. The command is session 20's, word for word."""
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

    # Guards: 27 November, my push watcher's note in five finished sessions made each close ask my yes.
    def test_close_holds_on_my_push_watchers_note_for_one_turn_only(self):
        """Session 20's close of session 21 was refused at 18:11 on 27 November: my push watcher had typed
        into it at 18:09, and session 21 had answered that note at 18:10."""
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

    # Guards: my own words to a session, lost behind my push watcher's note typed after them
    def test_close_still_refuses_my_own_words_typed_before_my_push_watchers_note(self):
        self.reported()
        self.talk(SESSION, [typed("13:45", "Also rename the flag, please.", 3), said("13:46", "Renamed.", 3),
                            typed("13:50", "My push watcher reports on f6a7b8c9, your push: GitHub's checks failed.", 4),
                            said("13:52", "Weighed.", 4)])
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn("I typed into it at 13:45", out)

    # Guards: 2 December at 12:35, my timer's late-run line made a checked mission's close read that I still spoke to it.
    def test_close_never_reads_my_timers_line_as_mine(self):
        late = tool.standstill.late_line("Proof", tool.standstill.epoch("2026-11-22T13:00:00"), "5 min")
        for line in (late, "My timer: session 22 waits on you since 13:40."):
            with self.subTest(line):
                self.setUp()
                self.reported()
                self.talk(SESSION, [typed("13:50", line, 3),
                                    said("13:52", "Read.\n\nYour move: Wait: session 09 checks E3.", 3)])
                out, code = self.close()
                self.assertEqual(code, 0, out)
                self.assertNotIn(SESSION, self.held)

    # Guards: my own words to a session, lost beside my timer's line
    def test_close_still_refuses_my_own_words_beside_my_timers_line(self):
        mine, timers = "Also rename the flag, please.", "My timer: session 22 waits on you since 13:40."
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
        """Seat BY's shell runs panes.py say once per reader, as a loop or a script of its own does:
        BY's transcript shows neither the number nor the words beside say. "" is no session's shell."""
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
        """Session 30 is mission P3 of lead 10's plan, its record naming no launcher, its launch line
        typed after lead 10 took it, as seat 33's was at 02:30 on 3 December."""
        self.planned("10")
        self.put("10/stages.json", {"stages": [{"name": "Stage A", "missions": [
            {"id": "P3", "name": "drive chain", "session": SESSION, "title": f"{SESSION}-a1-drive-chain",
             "file": ".claude/state/sessions/10/missions/P3-drive-chain.md"}]}]})
        self.put("10/driving.json", {SESSION: {"topic": "", "taken": TAKEN, "title": f"{SESSION}-a1-drive-chain",
                                               "session": f"sid-{SESSION}", "bookmark": ""}})
        self.talk(SESSION, [typed("13:01", line, 1),
                            said("13:30", "Done.\n\nYour move: Action: stop this session.", 1)], fresh=True)

    LAUNCH = "Read your mission file whole, .claude/state/sessions/10/missions/P3-drive-chain.md, then do what it says."

    # Guards: 2 and 3 December, seats 34 and 33 refused over their own launch line, their records naming no launcher.
    def test_close_never_reads_a_launch_line_as_mine(self):
        self.launched_bare(self.LAUNCH)
        out, code = self.close(by="10")
        self.assertEqual(code, 0, out)
        self.assertNotIn(SESSION, self.held)

    # Guards: my own first line, or words beside the launch line, taken for the launch's
    def test_close_still_refuses_my_own_line_beside_a_launch_line(self):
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

    # Guards: 3 December, seat 09's close refused at 00:04: session 03's loop typed one line into 06 and 09.
    def test_close_never_reads_its_closers_loop_as_mine(self):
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

    # Guards: 2 December, seat 07's close refused at 23:37: session 01 typed its lines through say.py.
    def test_close_never_reads_its_closers_script_as_mine(self):
        line = "Two small changes of mine, agreed on session 01's wave 6. One: a seat takes three hand-overs."
        self.reported()
        self.talk(DRIVER, [said("14:00", "Typing.", 1, "python3 .claude/state/sessions/01/say.py "
                                                       f"{SESSION} .claude/state/sessions/01/night-07.txt")])
        self.says(DRIVER, line, SESSION)
        self.arrived(line)
        out, code = self.close()
        self.assertEqual(code, 0, out)
        self.assertNotIn(SESSION, self.held)

    # Guards: a line a session typed that is neither the closer nor driven by it, read as mine
    def test_close_never_reads_another_sessions_line_as_mine(self):
        self.reported()
        self.seat("12", "neighbour", [])
        self.says("12", "Session 12's fix landed; carry on.", SESSION)
        self.arrived("Session 12's fix landed; carry on.")
        out, code = self.close()
        self.assertEqual(code, 0, out)
        self.assertNotIn(SESSION, self.held)

    # Guards: my own words lost behind a session's line, or taken for one, typed from a pane, 1100 or my own shell
    def test_close_still_refuses_my_own_line_beside_a_sessions(self):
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

    # Guards: a line kept for one session's say, hiding my own typing of the same words after it
    def test_close_still_refuses_the_same_words_typed_again_by_me(self):
        self.reported()
        self.seat("12", "neighbour", [])
        self.says("12", "Go on.", SESSION)
        self.arrived("Go on.", 1)
        self.arrived("Go on.", 2)
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn('"Go on."', out)

    # Guards: an earlier line of mine taken for a session's, which typed the same words only later
    def test_close_still_refuses_my_line_typed_before_a_session_typed_the_same(self):
        self.reported()
        self.talk(SESSION, [typed("13:50", "Go on.", 3), said("13:51", "Going.", 3)])
        self.seat("12", "neighbour", [])
        self.says("12", "Go on.", SESSION)
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn("I typed into it at 13:50", out)

    # Guards: ending a session another seat drives
    def test_close_refuses_a_session_another_seat_drives(self):
        self.reported()
        self.seat("10", "other-driver", [])
        out, code = self.close(by="10")
        self.assertEqual(code, 1, out)
        self.assertIn("does not drive", out)
        self.assertEqual(self.typed, [])

    def planned(self, lead: str) -> None:
        """Session 30 is mission A1 of LEAD's plan, a plan ruled, never handed: no drive.json."""
        self.seat(lead, "lead", [])
        self.held[SESSION]["title"] = f"{SESSION}-a1-drive-chain"
        self.put(f"{lead}/stages.json", {"stages": [{"name": "Stage A", "missions": [
            {"id": "A1", "name": "drive chain", "session": SESSION, "title": f"{SESSION}-a1-drive-chain"}]}]})
        self.reported()

    # Guards: 30 November, a lead's checked mission refused at its close while its drive was off
    def test_close_takes_a_mission_of_the_closers_own_plan_its_drive_off(self):
        self.planned("10")
        out, code = self.close(by="10")
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.isfile(os.path.join(registry.folder("10"), "reports", "A1", "report.md")), out)
        self.assertEqual(self.typed, [(f"pane-{SESSION}", tool.STOP)])
        self.assertNotIn(SESSION, self.held)

    # Guards: a seat closing another lead's mission, its plan naming it no more than a drive does
    def test_close_still_refuses_a_mission_of_another_seats_plan(self):
        self.planned("10")
        self.seat("12", "other-lead", [])
        out, code = self.close(by="12")
        self.assertEqual(code, 1, out)
        self.assertIn("does not drive", out)
        self.assertEqual(self.typed, [])

    # Guards: a session stopped before it wrote its report, the close no longer asking first
    def test_close_asks_for_the_report_first(self):
        out, code = self.close()
        self.assertEqual(code, 2, out)
        self.assertEqual(self.typed, [(f"pane-{SESSION}", tool.ASK)])
        self.assertIn(SESSION, self.held)
        self.assertFalse(os.path.exists(self.kept()))

    # Guards: the report and conversation of a session already gone, lost at its close
    def test_close_keeps_what_a_gone_session_left(self):
        self.reported()
        self.state = {"kind": "gone", "at": None, "reset": 0, "move": ""}
        out, code = self.close()
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.isfile(os.path.join(self.kept(), "report.md")))
        self.assertTrue(os.path.isfile(os.path.join(self.kept(), f"transcript-{SESSION}.md")))
        self.assertEqual(self.typed, [])
        self.assertIn("gone", out)

    # Guards: the conversation of a session stopped already, lost at its close
    def test_a_stopped_session_keeps_its_conversation(self):
        self.reported()
        os.remove(os.path.join(registry.folder(SESSION), "report.md"))
        rec = self.held.pop(SESSION)
        with patch.object(tool.transcripts, "find", return_value=(rec["transcript"], rec["title"])):
            out, code = self.close()
        self.assertEqual(code, 0, out)
        self.assertTrue(os.path.isfile(os.path.join(self.kept(), f"transcript-{SESSION}.md")))
        self.assertIn("stopped already", out)
        self.assertEqual(self.typed, [])

    def launched(self, by: str) -> None:
        """Session 30 launched by BY, its launch message landing in the second the drive took it,
        as session 06's did at 11:45:19 on 23 November."""
        self.seat(SESSION, "helper", [typed("13:00", "I want every open question sorted in two piles.", 1),
                                      said("13:30", "Done.\n\nYour move: Action: stop this session.", 1)])
        self.held[SESSION]["by"] = by
        self.reported()

    # Guards: ending a session whose first line nobody kept as a launch's: it is mine
    def test_a_first_line_no_launch_kept_still_holds(self):
        self.launched("12")
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn("I typed into it at 13:00", out)

    def prototyped(self, mark: str) -> None:
        """Session 30 works extra mission E9 of thinker 10, a prototype: my
        picks typed by Send on 1100, the last my lock-in, its objective MARK."""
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

    # Guards: ending a prototype's session while my picks are not yet locked in
    def test_close_still_refuses_my_picks_before_the_lock_in_is_marked(self):
        self.prototyped(" ")
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn("I typed into it at 13:50", out)

    # Guards: ending a prototype's session I spoke to again after my lock-in
    def test_close_still_refuses_my_own_words_after_a_marked_lock_in(self):
        self.prototyped("x")
        self.talk(SESSION, [typed("14:00", "Also keep the old one.", 4), said("14:01", "Kept.", 4)])
        out, code = self.close()
        self.assertEqual(code, 1, out)
        self.assertIn("I typed into it at 14:00", out)


LEAD, MISSION, OTHER = "30", "31", "22"


class TakeTest(unittest.TestCase):
    """A custom drive, outside a flow's chain, takes my latest words in the
    taker's conversation, naming the session by its number."""

    put, seat, talk = CloseTest.put, CloseTest.seat, CloseTest.talk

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
        self.held[OTHER]["by"] = "07"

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

    # ---- a custom drive -----------------------------------------------------

    def refused(self, out: str, code: int, why: str) -> None:
        self.assertEqual(code, 1, out)
        self.assertIn(f"Refused {OTHER}: {why}", out)
        self.assertEqual(len(out.strip().splitlines()), 1, out)
        self.assertNotIn(OTHER, self.driven())

    # Guards: a drive I never asked, which would answer a session as me
    def test_a_custom_drive_my_words_never_asked_is_refused(self):
        for words in ((), ("Looks good.",), ("Follow session 22.",), ("Stop driving session 22.",),
                      ("/1-team drive C2",), ("Read the docs of session 22.",), ("Partially drive 23 on the docs.",)):
            with self.subTest(words):
                self.setUp()
                self.said(*words)
                self.refused(*self.take(OTHER, topic="the docs"), "my latest words ask no drive of session 22")

    # Guards: an older ask of mine, since spent, still opening a drive
    def test_a_custom_drive_asked_before_my_latest_words_is_refused(self):
        """Only my last message counts: an older one asking the drive is spent."""
        self.said("Partially drive 22 on the docs.", "Thanks, that is all.")
        self.refused(*self.take(OTHER, topic="the docs"), "my latest words ask no drive of session 22")

    # Guards: a drive already ended taken again on the same words of mine
    def test_a_custom_drive_asked_before_an_earlier_drive_ended_is_refused(self):
        for command in (f"python3 .claude/tools/successor.py release {LEAD} {OTHER}",
                        f"python3 .claude/tools/successor.py release {LEAD} 31 {OTHER}",
                        f"python3 .claude/tools/successor.py close {OTHER} --by {LEAD}",
                        f'python3 .claude/tools/panes.py say --to {OTHER} --line "/9-session-stop now"'):
            with self.subTest(command):
                self.setUp()
                self.said("Partially drive 22 on the docs.", hh_mm="14:00")
                self.talk(LEAD, [said("14:05", "Released.", 9, command)])
                self.refused(*self.take(OTHER, topic="the docs"), "a drive of it ended since my latest words")

    def ruled(self, ruling: str, yes: str) -> None:
        """I ask a partial drive, the lead's turn ends on RULING, and my latest words answer it: YES."""
        self.talk(LEAD, [typed("14:00", "Partially drive session 22 on the docs.", 1),
                         said("14:01", f"Topic: the docs.\n\n**Your move**\n\n{ruling}", 1),
                         typed("14:02", yes, 2)])

    # Guards: a yes of mine to something else, or a no, opening a drive
    def test_a_custom_drive_any_other_yes_is_refused(self):
        for ruling, yes in (("Ruling: I drive session 23 on its docs.", "Yes"),
                            ("Ruling: keep the name `close`.", "Yes"),
                            ("Action: press Launch on 1100.", "Yes"),
                            ("Ruling: I drive session 22 on its docs.", "No, wait."),
                            ("Ruling: I stop driving session 22.", "Yes")):
            with self.subTest(ruling=ruling, yes=yes):
                self.setUp()
                self.ruled(ruling, yes)
                self.refused(*self.take(OTHER, topic="the docs"), "my latest words ask no drive of session 22")

    # Guards: the incident of 27 November: my "confirmed. proceed" refused, though my yes was plain.
    def test_a_custom_drive_my_confirm_or_proceed_is_my_yes(self):
        for yes in ("confirmed. proceed", "Confirm", "Proceed.", "Go ahead", "Sure"):
            with self.subTest(yes=yes):
                self.setUp()
                self.ruled("Ruling: I drive session 22 on its docs.", yes)
                out, code = self.take(OTHER, topic="the docs")
                self.assertEqual(code, 0, out)
                self.assertIn(OTHER, self.driven())

    # Guards: a refusal leaving me to guess which words it takes.
    def test_a_refused_drive_names_the_yes_words_it_takes(self):
        self.ruled("Ruling: I drive session 22 on its docs.", "No, wait.")
        out, _ = self.take(OTHER, topic="the docs")
        self.assertIn('"yes", "confirmed" or "proceed"', out)

    # Guards: a late yes of mine opening a drive an older turn asked about
    def test_a_custom_drive_a_yes_to_an_older_turns_ruling_is_refused(self):
        """Only the last turn's Ruling counts: a later turn with no Ruling stands between."""
        self.ruled("Ruling: I drive session 22 on its docs.", "Wait, what does the topic cover?")
        self.talk(LEAD, [said("14:03", "It covers the docs pages.\n\n**Your move**\n\nAnswer: say yes.", 2),
                         typed("14:04", "Yes", 3)])
        self.refused(*self.take(OTHER, topic="the docs"), "my latest words ask no drive of session 22")

    # Guards: a drive opened with my words unread
    def test_a_custom_drive_whose_conversation_cannot_be_read_is_refused(self):
        for make in (lambda: os.remove(self.held[LEAD]["transcript"]),
                     lambda: self.held[LEAD].pop("transcript"),
                     lambda: os.chmod(self.held[LEAD]["transcript"], 0)):
            with self.subTest(make):
                self.setUp()
                self.said("Partially drive 22 on the docs.")
                make()
                self.refused(*self.take(OTHER, topic="the docs"), "this seat's conversation cannot be read")

    # ---- a take and the seat's one wait ---------------------------------------

    def chained(self) -> None:
        """Mission 31, launched by lead 30, its drive in the lead's chain."""
        self.seat(MISSION, "agenda-rules", [typed("13:00", "Read your mission, A1.", 1)])
        self.held[MISSION]["by"] = LEAD

    def take_beside(self, *commands: str) -> tuple:
        """take 30 31, while lead 30's Claude, pid 130, runs COMMANDS as its own background shells."""
        live = {"sid-30": {"pid": 130, "status": "idle"}}
        procs = [(140, 130, "/bin/zsh -c snapshot")] + [(150 + i, 140, c) for i, c in enumerate(commands)]
        with patch.object(registry, "claude_records", return_value=live), \
                patch.object(tool.wake, "table", return_value=procs):
            return self.take(MISSION)

    # Guards: Wave 13, item 40, S7: a take, then no wait armed, and the session sat unwatched.
    def test_a_take_with_no_wait_running_names_the_wait_to_arm(self):
        self.chained()
        out, code = self.take_beside()
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines()[-1], "No wait runs for seat 30. Arm it now, in the background: "
                                               "`python3 .claude/tools/transcript.py wait --awake`.")

    # Guards: 3 December: my advisor holding a row of teams, its thinker refused without words of mine.
    def test_the_thinker_of_a_row_of_teams_is_taken_with_no_word_of_mine(self):
        record = {"state": "running", "thinker": "05", "answers": OTHER}
        self.put(f"{LEAD}/autonomous-drive/drive.json", record)
        self.assertEqual(self.take(OTHER)[1], 1, "a driver's drive names no row")
        self.put(f"{LEAD}/autonomous-drive/drive.json", {**record, "chain": True})
        out, code = self.take(OTHER)
        self.assertEqual(code, 0, out)
        self.assertIn(OTHER, self.driven())

    def test_a_take_beside_the_running_wait_joins_it(self):
        self.chained()
        out, code = self.take_beside("python3 .claude/tools/transcript.py wait --awake")
        self.assertEqual(code, 0, out)
        self.assertEqual(out.splitlines()[-1], "Your one wait runs: it hears session 31 now. Arm nothing.")
        self.assertIn(MISSION, tool.successor.watching(LEAD))

    def test_a_wait_naming_sessions_never_covers_a_take(self):
        self.chained()
        out, _ = self.take_beside("python3 .claude/tools/transcript.py wait 22 --since 2026-11-22T13:00:00")
        self.assertTrue(out.splitlines()[-1].startswith("No wait runs for seat 30."), out)

    def test_a_wait_for_helpers_never_covers_a_take(self):
        self.chained()
        out, _ = self.take_beside("python3 .claude/tools/transcript.py wait /x/a-results.md /x/b-results.md --all --awake")
        self.assertTrue(out.splitlines()[-1].startswith("No wait runs for seat 30."), out)

    # Guards: Wave 13, item 40, S33: a driver armed its wait again on a lead whose plan had ended.
    def test_due_closes_a_lead_whose_plan_ended_before_any_wait(self):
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

    # Guards: 3 December, wave 8 item 26: a mission past 70% of its context, its thinker never asked to split it.
    def test_due_names_a_working_mission_past_70_to_split(self):
        self.chained()
        self.put(f"{LEAD}/stages.json", {"stages": [{"name": "A", "missions": []}]})
        self.take(MISSION)

        def due(pct: int, kind: str) -> str:
            out = io.StringIO()
            with patch.object(tool.successor, "due", return_value=(pct, 92, False)), \
                    patch.object(tool.finish, "read", return_value=finish_found(kind)), \
                    patch.object(tool.wake, "waiting", return_value=False), \
                    patch.object(sys, "argv", ["successor.py", "due", LEAD, MISSION]), contextlib.redirect_stdout(out):
                tool.main()
            return out.getvalue().splitlines()[0]

        finish_found = tool.finish.found
        self.assertEqual(due(70, "working"),
                         "Drive on 31: 70%, under 92%. Past 70%: ask your thinker, once, to split it.")
        self.assertEqual(due(69, "working"), "Drive on 31: 69%, under 92%. Past 60%: read it for a fault. "
                         "Split its work or its tests, or keep it and launch ready work beside it.")
        self.assertEqual(due(59, "working"), "Drive on 31: 59%, under 92%.")
        self.assertEqual(due(70, "idle"), "Drive on 31: 70%, under 92%.")

    # Guards: a refused take still taking some of its sessions
    def test_a_custom_drive_refused_takes_none_of_the_others(self):
        self.seat(MISSION, "agenda-rules", [typed("13:00", "Read your mission, A1.", 1)])
        self.held[MISSION]["by"] = LEAD
        out, code = self.take(MISSION, OTHER)
        self.assertEqual(code, 1, out)
        self.assertEqual(self.driven(), {})


if __name__ == "__main__":
    unittest.main()
