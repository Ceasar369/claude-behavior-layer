#!/usr/bin/env python3
"""Reason: a ruled flow. Checks my advisor's launch is refused unless my words ask it, and which rows a launch takes."""

import importlib.util
import json
import os
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("launch_tool_test", os.path.join(HERE, "launch.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
import launch  # noqa: E402  lib/launch.py, which the tool put in reach
import heavy  # noqa: E402
import needs  # noqa: E402
import prototypes  # noqa: E402
import registry  # noqa: E402

# No launch here waits on this Mac's real test line.
heavy.queued = lambda: 0


class Refusals(unittest.TestCase):
    # Guards: my agree on a fix leaving its builder waiting on a press; a launch I never agreed going out on one.
    def test_my_agree_launches_its_builder_and_nothing_else(self):
        self.assertEqual(tool.refusal("01-advisor", "session", "me"), "")
        with tempfile.TemporaryDirectory() as top:
            for k, sent in ((1, "yes"), (2, "")):
                with open(os.path.join(top, f"wave-{k}.md"), "w") as f:
                    f.write(f"# Wave {k}\nsent: {sent}\n\n## 4 · Yes. A fix.\nquestion: Which?\nagree: yes\n\n"
                            "## 5 · Yes. Another.\nquestion: Which?\nagree:\nfeedback: No.\n\n"
                            "## 6 · It slips.\nkind: explaining\nquestion: Why?\nagree: yes\n")
            build = "Build it. Done when: the page reads well."
            with mock.patch("waves.folder", lambda nn: top):
                why = lambda items, message=build: tool.refusal("01-advisor", "session", "", "01", message, items)
                self.assertEqual(why("1.4"), "")
                self.assertEqual(why("1.4", "/team-drive itself Cut .claude/skills/thinker-advisor/SKILL.md."), "")
                for items in ("1.5", "1.6", "1.4, 1.5", "2.4", "3.4", "1.9", "four"):
                    self.assertIn("is no item I agreed", why(items), items)
                for message in ("/3-thinker the themes page.", "Run `/1-team`.", "Think it. Done when: I agree your wave.", ""):
                    self.assertEqual(why("1.4", message), tool.NO_BUILDER, message)

    # Guards: a launch by number onto a seat a Codex session holds, its tab closed, never stopped.
    def test_a_launch_by_number_onto_a_held_seat_is_refused_with_both_proposals(self):
        seats = {"06": {"number": "06", "title": "06-prototype-limits", "session_id": "codex-06", "pid": 0}}
        with mock.patch.object(registry, "entries", lambda: seats), \
                mock.patch.object(registry, "claude_records", lambda: {}), \
                mock.patch.object(registry, "work", lambda n: []), \
                mock.patch.object(registry, "reserved", lambda n: False), \
                mock.patch.object(launch, "free", lambda **k: ["07"]):
            why = tool.held_seat("6", "01")
            self.assertIn("06-prototype-limits", why)
            self.assertIn("launching it as 07", why)
            self.assertIn("`session-resume 06`", why)
            self.assertEqual(tool.held_seat("08", "01"), "")

    # Guards: my advisor readying a page when my words asked it to launch a session and drive it.
    def test_my_advisor_launches_the_session_my_newest_message_asks_for_and_no_other(self):
        with tempfile.TemporaryDirectory() as top:
            said = os.path.join(top, "01.jsonl")

            def launches(words: str, purpose: str = "", before: str = "") -> str:
                with open(said, "a") as f:
                    if before:
                        f.write(json.dumps({"type": "assistant", "message": {"content": [
                            {"type": "text", "text": before}]}}) + "\n")
                    f.write(json.dumps({"type": "user", "message": {"content": words}}) + "\n")
                return tool.refusal("01-advisor", "session", purpose, "01")
            with mock.patch.object(registry, "entries", lambda: {"01": {"transcript": said}}):
                for words in ("I would like for you to please launch a session as session number 5 and fully drive it.",
                              "Launch two builders for the themes page.", "Can you start a new session on the export?",
                              "It reads well, launch it.", "Clone session 01.", "Don't wait, launch a session now."):
                    self.assertEqual(launches(words), "", words)
                    self.assertEqual(launches(words, "help"), "", words)
                self.assertEqual(launches("Yes.", before="Your move\n\nRuling: launch a session on the export."), "")
                for words in ("Which rows are clear?",
                              "Do not commit, push or deploy anything, and launch nothing for it.",
                              "Don't launch a session yet.", "Do not push or launch a session.",
                              "Why did you launch a session?", "Should we launch a session on it?",
                              "I do not want you to launch a session.", "Read the launch session's report.",
                              "Launch no session."):
                    self.assertEqual(launches(words), tool.ADVISOR_REFUSED, words)
                    self.assertEqual(launches(words, "help"), tool.ADVISOR_REFUSED, words)

    # Guards: a line another session typed read as my asking, and a builder starting on a full test line.
    def test_a_line_another_session_typed_is_never_my_words_asking_a_launch(self):
        import typist
        with tempfile.TemporaryDirectory() as top:
            work, said = os.path.join(top, "sessions"), os.path.join(top, "05.jsonl")
            os.makedirs(os.path.join(work, "05"))
            with open(os.path.join(work, "05", "record.json"), "w") as f:
                json.dump({"claimed": ""}, f)
            with mock.patch.object(registry, "WORK", work), \
                    mock.patch.object(registry, "entries", lambda: {"05": {"transcript": said}}):
                typist.note("05", "Launch two builders for the themes page.", "07")
                for words, want in (("Launch two builders for the themes page.", False), ("Launch a builder.", True),
                                    ("Which rows are clear?", False), ("/session-new fix the themes page", True),
                                    ("Launch a writer.", True), ("Have a new session fix it.", True),
                                    ("launch the two missions", True), ("Don't start a session.", False)):
                    with open(said, "a") as f:
                        f.write(json.dumps({"type": "user", "timestamp": "2099-12-01T10:00:00.000Z",
                                            "message": {"content": words}}) + "\n")
                    self.assertEqual(tool.wanted("05"), want, words)

    # Guards: a team lead, a session I think with, a successor or a test pane held as a builder is.
    def test_only_a_new_builder_waits_on_the_test_line(self):
        for row, want in (({"message": "Read your mission, then work it."}, True),
                          ({"message": "Fix it.", "work": "Code: edits spelled out"}, True),
                          ({"message": "Build the docs.", "for": "help"}, True),
                          ({"message": "Fix it.", "for": "me"}, False), ({"message": "Try it.", "for": "test"}, False),
                          ({"message": "Look.", "work": "A lookup"}, False), ({"message": "/team-drive take 05"}, False),
                          ({"message": "/1-team"}, False), ({"message": "/team-drive itself Fix it."}, True), ({"message": "Go on.", "clone": "05"}, False),
                          ({"message": "First, run the skill `0-session` with exactly `05 keep`."}, False),
                          ({"kind": "browser", "site": 7204, "message": "x"}, False)):
            self.assertEqual(launch.builds(row), want, row)

    # Guards: a session driving itself with nobody following it, its finish never told.
    def test_a_session_driving_itself_is_followed_by_the_advisor_that_launched_it(self):
        taken = []
        seats = {"01": {"title": "01-advisor"}, "02": {"title": "02-themes"}}
        with mock.patch.object(registry, "entries", lambda: seats), \
                mock.patch.object(tool.follow, "take", lambda mm, nn, *a: taken.append((mm, nn))):
            self.assertIn("01 follows 09", tool.followed("01", "09"))
            self.assertEqual(tool.followed("02", "09"), "")
        self.assertEqual(taken, [("01", "09")])

    # Guards: a clear fix row waiting on my press until morning, my advisor's
    # launch refused; a night launch with no goodnight, or saying push when my goodnight never did.
    def test_my_advisor_launches_a_clear_row_at_night_only_after_my_goodnight(self):
        with tempfile.TemporaryDirectory() as top, \
                mock.patch.object(registry, "WORK", os.path.join(top, "sessions")):
            registry.write_whole(os.path.join(registry.folder("07"), registry.RECORD),
                                 json.dumps({"number": "07", "claimed": "2026-01-01T00:00:00"}))
            # Said to any session: my advisor hears it all the same.
            mine = lambda words: tool.night.hear("07", words)

            def night(message: str = "Fix the export. Done when: a save prints no refusal.") -> str:
                return tool.refusal("01-advisor", "session", "night", "01", message)
            with mock.patch.object(registry, "entries", dict), mock.patch.object(registry, "claude_records", dict):
                mine("Which rows are clear?")
                self.assertEqual(night(), tool.NIGHT_REFUSED)
                mine("I don't go to sleep yet.")
                self.assertEqual(night(), tool.NIGHT_REFUSED)
                mine("Goodnight. Drive the clear rows.")
                self.assertEqual(night(), "")
                self.assertEqual(night("Fix it, then /8-ship push."), tool.NIGHT_PUSH_REFUSED)
                mine("I'm going to sleep. Drive them, and push.")
                self.assertEqual(night("Fix it, then /8-ship push."), "")
                mine("Morning. Hold the launches.")
                self.assertEqual(night(), tool.NIGHT_REFUSED)
        self.assertIn("night", tool.successor.LAUNCHED)

    # Guards: a team lead launched on Fable medium, its row Opus high; a prototype session on Fable
    # high, its row Opus xhigh. A resumed session keeps its own model; my own words win over the chart.
    # The chart's seed alone: a row I change on System changes no test.
    @mock.patch.object(launch.models_chart, "saved", lambda: {})
    def test_a_launch_follows_its_chart_row_unless_it_keeps_its_own_or_my_words_set_it(self):
        lead = "Leading a team"

        def row(**k) -> dict:
            return {"n": "77", "name": "night two", "message": "Go.", **k}

        def off(r: dict, work: str = "", mine: str = "") -> str:
            """The tool's refusal, then the check problems() runs on a row naming its work."""
            return tool.off_chart(r, work, mine, "12") or (launch.charted(r) if r.get("work") else "")

        self.assertIn("--work", off(row()))
        r = row()
        self.assertEqual(off(r, lead), "")
        # Its account is no part of its row: System gives it at launch.
        self.assertEqual((r["model"], r["effort"], r.get("account")), ("opus", "high", None))
        self.assertEqual(off(row(), "A prototype session"), "")
        for named, why in (({"model": "fable", "effort": "medium"}, "launches opus, not fable"),
                           ({"effort": "medium"}, "at high, not medium")):
            with self.subTest(named=named):
                self.assertIn(why, off(row(**named), lead))
        self.assertEqual(off(row(account="3"), lead), "")
        self.assertIn("no row of", off(row(), "A team lead"))
        # A prototype round goes to Codex with no words of mine, on the account, model and effort I ruled.
        r = row(ai="codex-1")
        self.assertEqual(off(r, "A prototype round"), "")
        self.assertEqual((r["ai"], r["model"], r["effort"]), ("codex-1", "gpt-6.3-astra", "high"))
        self.assertIn("not xhigh", off(row(ai="codex-1", effort="xhigh"), "A prototype round"))
        self.assertIn("not gemini-1", off(row(ai="gemini-1"), "A prototype round"))
        self.assertEqual(off(row(ai="codex-1")), tool.AI_UNSAID)
        # A clone, or a successor taking its seat, names no row and passes.
        self.assertEqual(off(row(clone="01")), "")
        self.assertEqual(off(row(message="First, run the skill `0-session` with exactly `23 keep`. Then go on.")), "")
        # My words set it: they pass once a message of mine to the caller holds them.
        with tempfile.TemporaryDirectory() as top:
            said = os.path.join(top, "12.jsonl")
            with open(said, "w") as f:
                f.write(json.dumps({"type": "user", "message": {"content": "Launch it on Fable  high, for this one."}})
                        + "\n")
            with mock.patch.object(registry, "entries", lambda: {"12": {"transcript": said}}):
                self.assertEqual(off(row(model="fable", effort="high"), mine="fable high, for this one"), "")
                self.assertEqual(off(row(), mine="Opus max"), tool.MINE_UNSAID)
                # A bug that happened: my words typed beside a paste were dropped, and the launch refused.
                with open(said, "a") as f:
                    f.write(json.dumps({"type": "user", "message": {"content": (
                        '\n\n<pasted_content id="903e">\nLaunch a session as session 11.\n</pasted_content id="903e">'
                        "\n\n  please make sure to launch it on account 4 fable high")}}) + "\n")
                for words in ("launch it on account 4 fable high", "Launch a session as session 11."):
                    self.assertEqual(off(row(model="fable", effort="high"), mine=words), "", words)
                # My feedback on a wave I sent named a helper's model, and its launch was refused.
                import waves
                wave = os.path.join(top, "wave-1.md")
                with open(wave, "w") as f:
                    f.write("# Wave 1\nsent: yes\n\n## 1 · Yes. Keep it.\nquestion: Keep it?\nagree:\n"
                            "feedback: Launch it on Opus max.\n")
                with mock.patch.object(waves, "waves", lambda nn: [(1, wave)]):
                    self.assertEqual(off(row(model="opus", effort="max"), mine="Opus max"), "")

    # A ruled flow: a model banned on the account my rule
    # gives it runs its row's backup, on the backup's own account; both
    # banned, the launch is refused, and a row naming no backup with it.
    def test_a_banned_model_runs_its_backup_on_its_own_account_or_is_refused(self):
        rule = {"fable": {"medium": "3"}, "opus": {"xhigh": "4", "high": "3"}}
        thinker = {"n": "77", "name": "thinker", "message": "Go.", "work": "Thinking with me"}
        with tempfile.TemporaryDirectory() as top, \
                mock.patch.object(launch.models_chart, "FILE", os.path.join(top, "chart.json")), \
                mock.patch.object(launch.accounts, "rule", lambda: rule), \
                mock.patch.object(launch, "gave", lambda r, line: r.setdefault("said", line)):
            launch.take_row(thinker)
            self.assertEqual((thinker["model"], thinker["effort"]), ("fable", "medium"))
            with mock.patch.object(launch.accounts, "bans", lambda: {}):
                self.assertEqual(launch.swap(dict(thinker), "3"), "3")
            with mock.patch.object(launch.accounts, "bans", lambda: {"fable": ["3"]}):
                r = dict(thinker)
                self.assertEqual(launch.swap(r, "3"), "4")
                self.assertEqual((r["model"], r["effort"]), ("opus", "xhigh"))
                self.assertIn("runs on account 4", r["said"])
                self.assertEqual(launch.ban_refusal(dict(thinker)), "")
            with mock.patch.object(launch.accounts, "bans", lambda: {"fable": ["3"], "opus": ["4"]}):
                self.assertIn("is banned on account 4", launch.ban_refusal(dict(thinker)))
                with self.assertRaises(launch.Banned):
                    launch.swap(dict(thinker), "3")
                # My words name no row, so no backup: refused.
                mine = {"n": "77", "name": "mine", "message": "Go.", "model": "fable", "effort": "medium"}
                self.assertIn("no backup", launch.ban_refusal(mine))
            # A backup is never saved above its row.
            self.assertIn("never above", launch.models_chart.save("Advising me", "backup", "fable", "low"))
            self.assertEqual(launch.models_chart.save("Advising me", "runs", "opus", "low"), "")
            self.assertEqual(launch.chart()["Advising me"]["backup"], {"model": "opus", "effort": "low"})


class PlannedSeat(unittest.TestCase):
    """An unclaimed seat holds its team's plan. Another seat holds a stopped session's work."""

    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        for target, name, value in ((registry, "WORK", self.root.name), (registry, "ROOT", self.root.name),
                                    (launch, "live", lambda: set()), (launch, "line", lambda row: "claude")):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)
        for n, name, text in (("40", "stages.json", json.dumps({"stages": []})), ("40", "missions/A1-one.md", "# A1"),
                              ("40", "planned", "01\n"), ("41", "report.md", "Mine.")):
            path = os.path.join(registry.folder(n), name)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(text)

    def wrong(self, n: str, message: str) -> list:
        return launch.problems([{"n": n, "name": "night two", "message": message}])

    # Guards: a team's press launching nothing: its own plan read as a stopped session's work.
    # Any other launch on that seat would claim the plan's folder; a stopped session's work is still refused.
    def test_a_team_alone_launches_on_the_seat_its_plan_waits_in(self):
        self.assertEqual(self.wrong("40", "/team-drive take 01"), [])
        for message in ("Go.", "/team-drive take 02", "/team-drive take 010", ""):
            self.assertEqual(self.wrong("40", message),
                             ["Row 1: 40's folder holds its team's plan, for session 01's row of teams alone."], message)
        self.assertEqual(self.wrong("41", "/team-drive take 01"),
                         ["Row 1: 41's folder holds a stopped session's work."])

    # Guards: a team's mission writer taking a builder's seat, so eight missions ran instead of nine.
    def test_a_teams_mission_writer_sits_outside_its_nine_seats(self):
        with open(os.path.join(registry.folder("40"), "stages.json"), "w") as f:
            json.dump({"stages": [{"missions": [{"id": "AA", "name": "search totals"}]}]}, f)
        with mock.patch.object(registry, "entries", lambda: {"40": {"number": "40"}}), \
                mock.patch.object(registry, "claude_records", lambda: {}):
            self.assertFalse([n for n in launch.free(by="40", name="40 mission writer") if n[0] == "4"])
            self.assertEqual(launch.free(by="40", name="search totals")[0], "42")
            self.assertEqual(launch.free(by="40", name="40 try one")[0], "42")


class TwoSeats(unittest.TestCase):
    """No session runs: 01, my advisor's seat, and 02, my behaviour lead's, are both free."""

    def test_no_unnamed_launch_takes_my_two_seats(self):
        import contextlib
        import io
        import sys
        import page
        import prototype_ask
        lp = page.tool("launch-page")
        with tempfile.TemporaryDirectory() as top, contextlib.ExitStack() as stack:
            for target, name, value in ((registry, "WORK", top), (registry, "entries", lambda: {}),
                                        (registry, "claude_records", lambda *a, **k: {}),
                                        (launch.panes, "me", lambda: "P"), (launch.panes, "numbers", lambda: {}),
                                        (launch.ais, "build_copy", lambda n: os.path.join(top, f"build-{n}")),
                                        (launch, "problems", lambda rows: []), (launch, "place", lambda *a: "PANE"),
                                        (launch, "start", lambda *a: None), (launch, "arrive", lambda *a: True),
                                        (tool, "off_chart", lambda *a: ""), (prototype_ask.iterm, "tree", lambda: [])):
                stack.enter_context(mock.patch.object(target, name, value))

            def launched(*flags: str) -> str:
                out = io.StringIO()
                with mock.patch.object(sys, "argv", ["launch.py", "session", "--name", "themes", *flags]), \
                        contextlib.redirect_stdout(out):
                    tool.main()
                registry.release(out.getvalue().split()[-1])
                return out.getvalue().split()[-1]
            rows = [{"uid": 1, "name": "themes"}, {"uid": 2, "name": "docs"}]
            launch.fill(rows, lp.free("50", rows), ("N1", "N1"), [], "50")
            drawer = prototype_ask.seat("themes")["n"]
            registry.release(drawer)
            got = {"launch.py": launched(), "a launch page": rows[0]["n"], "a drawer": drawer}
            print("no number named:", got)
            self.assertEqual(got, {"launch.py": "03", "a launch page": "03", "a drawer": "03"})
            self.assertEqual(rows[1]["n"], "04")
            # A driver's launches count up from its own number, then round: never onto either seat.
            with mock.patch.object(launch, "driver", lambda n: True):
                self.assertFalse({"01", "02"} & set(launch.free(by="50")))
            # A number my own words name still wins.
            self.assertEqual(launched("--number", "2"), "02")


class DrawerSeat(unittest.TestCase):
    """Session 10 leads a team: 11 works its mission AL, and AM, "partner page", waits. 11's launches go through the tools."""

    def setUp(self):
        import page
        import prototype_ask
        self.ask, self.page = prototype_ask, page.tool("launch-page")
        top = tempfile.TemporaryDirectory()
        self.addCleanup(top.cleanup)
        self.top = top.name
        held = {n: {"number": n, "session_id": f"s{n}", "title": f"{n}-seat"} for n in ("10", "11")}
        for target, name, value in ((registry, "WORK", self.top), (registry, "entries", lambda: held),
                                    (registry, "claude_records", lambda *a, **k: {"s10": {"pid": 10}, "s11": {"pid": 11}}),
                                    (launch.panes, "me", lambda: "P"), (launch.panes, "numbers", lambda: {"P": "11"}),
                                    (launch.ais, "build_copy", lambda n: os.path.join(self.top, f"build-{n}")),
                                    (launch, "problems", lambda rows: []), (launch, "place", lambda *a: "PANE"),
                                    (launch, "start", lambda *a: None), (launch, "arrive", lambda *a: True),
                                    (tool, "off_chart", lambda *a: ""), (prototype_ask.iterm, "tree", lambda: [])):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)
        os.makedirs(registry.folder("10"))
        with open(os.path.join(registry.folder("10"), "stages.json"), "w") as f:
            json.dump({"stages": [{"missions": [{"id": "AL", "name": "web console"},
                                                {"id": "AM", "name": "partner page"}]}]}, f)

    def launched(self, name: str, *flags: str) -> str:
        """The number launch.py gives, still held once it returns, as a launch beside the next one is."""
        import contextlib
        import io
        import sys
        out = io.StringIO()
        with mock.patch.object(sys, "argv", ["launch.py", "session", "--name", name, *flags]), \
                contextlib.redirect_stdout(out):
            tool.main()
        return out.getvalue().split()[1]

    RECIPE = "Draw g1. Read `knowledge/0010-playbook/0014-prototyping/prototyping-protocols/protocol-the-prototyping-recipe.md`, whole."

    # Guards: two sessions a team's mission opened to draw for it taking 13 and 15, four of that team's nine numbers drawing.
    def test_a_drawer_sits_outside_every_team_whatever_opens_it(self):
        on_page = [{"uid": 1, "name": "themes", "message": self.RECIPE}]
        got = {"its work, on Codex": self.launched("console screens", "--work", "A prototype round"),
               "its message, named as a mission": self.launched("partner page", "--ai", "codex", "--message", self.RECIPE),
               "Claude": self.launched("themes look", "--work", "A prototype session")}
        launch.fill(on_page, self.page.free("11", on_page), ("N1", "N1"), [], "11")
        got["a launch page"] = on_page[0]["n"]
        got["prototype.py ask"] = self.ask.seat("themes", "")["n"]
        print("a drawer session 11 opens:", got)
        self.assertEqual(list(got.values()), ["03", "04", "05", "06", "06"])
        # 06 is held by the last. A closed session's copy of my code stands under 07: a drawer makes its own.
        os.makedirs(os.path.join(self.top, "build-07"))
        rest = [self.launched("themes", "--work", "A prototype round") for _ in range(3)]
        print("then, 07's old copy standing:", rest)
        self.assertEqual(rest, ["08", "09", "20"])

    def test_a_mission_its_helper_its_writer_and_a_number_i_name_keep_what_they_take(self):
        mission = "Read your mission, .claude/state/sessions/10/missions/AM-partner.md, whole. It names " + self.RECIPE
        got = {"a mission": self.launched("partner page", "--work", "A prototype session", "--message", mission),
               "its helper": self.launched("AL helper look", "--for", "help", "--message", self.RECIPE),
               "its writer": self.launched("10 mission writer", "--message", "/team-mission 10"),
               "a number I name": self.launched("themes", "--work", "A prototype round", "--number", "17")}
        print("kept:", got)
        self.assertEqual(got, {"a mission": "12", "its helper": "13", "its writer": "03", "a number I name": "17"})

    # Guards: a drawer refused on a held number told to take one of its team's.
    def test_a_drawer_refused_a_held_number_is_proposed_one_outside_its_team(self):
        self.assertIn("launching it as 03", tool.held_seat("11", "11", {"work": "A prototype round"}))


class WinnerHeld(unittest.TestCase):
    """A session builds company-tab's winner, g1/v1. A mission for a coder names its file."""

    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        app = os.path.join(root.name, "code", "prototypes")
        self.mission = ".claude/state/sessions/04/missions/AA-company.md"
        for path, text in (("code/prototypes/company-tab/g1.json",
                            json.dumps({"generation": 1, "locked": True, "variations": [{"id": "v1"}]})),
                           ("code/prototypes/company-tab/builder.json",
                            json.dumps({"number": "09", "session_id": "s09"})),
                           (self.mission, "## Read first, whole\n- `code/prototypes/src/routes/company-tab/g1/v1.tsx`\n")):
            full = os.path.join(root.name, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w") as f:
                f.write(text)
        held = {nn: {"session_id": f"s{nn}", "title": f"{nn}-seat"} for nn in ("04", "09", "12")}
        self.running = {"s04": {"pid": 4}, "s09": {"pid": 9}, "s12": {"pid": 12}}
        for target, name, value in ((registry, "WORK", os.path.join(root.name, "sessions")),
                                    (registry, "ROOT", root.name), (registry, "entries", lambda: held),
                                    (registry, "claude_records", lambda *a: self.running),
                                    (prototypes, "APP", app),
                                    (launch, "live", lambda: set()), (launch, "line", lambda row: "claude")):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)

    def wrong(self) -> list:
        return launch.problems([{"n": "12", "name": "company tab", "message": f"Read your mission, {self.mission}."}])

    # Guards: a coder's row readied on a mission naming company-tab's winner,
    # which would take a running builder's mark silently, with no word of mine.
    def test_a_running_builder_keeps_its_winner_until_my_words_move_it_or_it_ends(self):
        builder = lambda: prototypes.builder("company-tab")[0]  # noqa: E731
        self.assertEqual(self.wrong(), ["Row 1: its mission names company-tab's winner, and session 09 builds it "
                                        "while it runs. Only my words move it: \"Session 12 builds company-tab.\""])
        # The mission, read in another session's first message, takes nothing either.
        self.assertEqual(prototypes.told(f"Read your mission, {self.mission}.", "s12"), [])
        self.assertEqual(builder(), "09")
        # My sentence moves the mark, and the launch passes.
        self.assertEqual(prototypes.told("Session 12 builds company-tab.", "s04"), [("company-tab", "12")])
        self.assertEqual((builder(), self.wrong()), ("12", []))
        # Back on 09, then 09 ends: its winner is free, for the launch and the mission alike.
        prototypes.mark("company-tab", "09")
        self.assertEqual(len(self.wrong()), 1)
        del self.running["s09"]
        self.assertEqual(self.wrong(), [])
        self.assertEqual(prototypes.told(f"Read your mission, {self.mission}.", "s12"), [("company-tab", "12")])

    # Guards: a team's nine missions building one locked look, each refused once the first had launched.
    def test_one_plans_missions_share_a_locked_look_and_an_outsider_is_refused(self):
        def stand(*sessions) -> None:
            os.makedirs(registry.folder("04"), exist_ok=True)
            with open(os.path.join(registry.folder("04"), "stages.json"), "w") as f:
                json.dump({"stages": [{"missions": [
                    {"id": k, "name": name, "file": self.mission, **({"session": n, "title": f"{n}-seat"} if n else {})}
                    for (k, name), n in zip((("AA", "company tab"), ("AB", "company words")), sessions)]}]}, f)

        def row(name: str, message: str = "") -> list:
            return launch.problems([{"n": "12", "name": name,
                                     "message": message or launch.told(self.mission)}])
        outsider = ["Row 1: its mission names company-tab's winner, and session 09 builds it while it runs. "
                    "Only my words move it: \"Session 12 builds company-tab.\""]
        stand("", "")
        self.assertEqual(row("company tab"), outsider)
        stand("09", "")
        prototypes.mark("company-tab", "09")
        self.assertEqual(row("company words"), [])
        self.assertEqual(row("04 mission writer", "Run /team-mission 04, from `.claude/state/sessions/04/missions/AA-company.md`."), [])
        self.assertEqual(row("night two"), outsider)
        # The first mission ended, its plan did not: the look stays the plan's, and its next mission takes it.
        stand("71", "")
        self.running.pop("s09")
        self.assertEqual(row("company words"), [])
        self.assertIn("session 04 builds it", row("night two")[0])
        self.assertEqual(prototypes.told(f"Read {self.mission}.", "s12"), [])
        stand("71", "12")
        self.assertEqual(prototypes.told(f"Read {self.mission}.", "s12"), [("company-tab", "12")])
        # Every mission stopped: nobody keeps it.
        stand("71", "72")
        self.assertEqual(row("night two"), [])


class Going(unittest.TestCase):
    """A1 stopped, checked. A5 and B1 need A1, B2 needs B1; the rows stand in their ids' order, one with no mission."""

    PLAN = {"stages": [
        {"name": "Stage A", "pause": "look", "missions": [{"id": "A1", "name": "one", "session": "71"},
                                                          {"id": "A2", "name": "two"}]},
        {"name": "Stage B", "missions": [{"id": "B1", "name": "three", "needs": [{"on": "A1", "result": "its work"}]},
                                         {"id": "A5", "name": "four", "needs": [{"on": "A1", "result": "its work"}]}]},
        {"name": "Stage C", "missions": [{"id": "B2", "name": "five", "needs": [{"on": "B1", "result": "its work"}]}]}]}
    ROWS = [{"uid": 1, "mission": "A2"}, {"uid": 2, "mission": "A5"}, {"uid": 3, "name": "mine"},
            {"uid": 4, "mission": "B1"}, {"uid": 5, "mission": "B2"}]

    def taken(self, passed: list, seats: int) -> list:
        ready = needs.ready(self.PLAN, {"A1"}, {"A1"}, passed)
        return [r.get("mission", "none") for r in launch.going(self.ROWS, ready, seats)]

    # Guards: a launch choosing or ordering its rows by a mission's letter
    def test_a_launch_takes_the_same_rows_where_a_letter_differs_from_its_stage(self):
        """A launch takes the same rows, in the same order, whatever a row's stage reads."""
        self.assertEqual(needs.faults(self.PLAN, "70", {"A1"}), [])
        # Stage A's pause holds A5, of stage B, its letter A or not.
        self.assertEqual(self.taken([], 9), ["A2", "none"])
        # Passed, each ready row goes, in the page's order.
        self.assertEqual(self.taken(["A"], 9), ["A2", "A5", "none", "B1"])
        # Two seats go to the plan's first two, so B1 goes before A5.
        self.assertEqual(self.taken(["A"], 2), ["A2", "none", "B1"])
        self.assertEqual(self.taken(["A"], 0), ["none"])


class NumberedAccount(unittest.TestCase):
    """A launch page holds one row naming account 3 as a number; account 3 is logged in, under its limit."""

    # Guards: such a row crashing its launch with KeyError: 3, its message never typed.
    def test_a_row_naming_account_3_as_a_number_launches_on_account_3(self):
        import accounts
        import finish
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        acct = os.path.join(root.name, "account-b")
        os.makedirs(acct)
        with open(os.path.join(acct, ".claude.json"), "w") as f:
            json.dump({"oauthAccount": {"accountUuid": "u-3"}}, f)
        typed = []
        for target, name, value in ((registry, "WORK", root.name), (registry, "ROOT", root.name),
                                    (accounts, "ACCOUNTS", {"3": {"folder": acct}}),
                                    (accounts, "take", lambda: self.fail("a named account takes no turn")),
                                    (finish, "past", lambda a: False), (launch.panes, "settle", lambda pane: None),
                                    (launch.panes, "say", lambda pane, line: typed.append(line) or True),
                                    (launch, "line", lambda row: f"boot on account {row['account']}")):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)
        os.makedirs(registry.folder("30"), exist_ok=True)
        with open(launch.path("30"), "w") as f:
            json.dump({"rows": [{"uid": 1, "name": "docs", "message": "Go.", "account": 3}]}, f)
        row = launch.read("30")[0]
        launch.start(row, "pane-1")
        self.assertEqual((row["account"], typed), ("3", ["boot on account 3"]))


class ChromeHelper(unittest.TestCase):
    """A session launched with --chrome starts with that profile's server alone, passed as one quoted JSON string."""

    def test_chrome_profile_6_adds_its_server_alone_to_the_boot_line(self):
        import shlex
        row = {"n": "31", "name": "click", "message": "Go.", "account": "1", "chrome": "Profile 6"}
        with mock.patch.object(launch, "default", lambda: {"model": "opus", "effort": "medium"}), \
                mock.patch.object(launch.panes, "CONFIG", {"1": ""}):
            words = shlex.split(launch.line(row))
            self.assertEqual(launch.line({**row, "chrome": ""}).count("--mcp-config"), 0)
        given = json.loads(words[words.index("--mcp-config") + 1])
        self.assertEqual(list(given["mcpServers"]), ["chrome-profile-6"])
        self.assertIn("--profile-dir-name 'Profile 6'", given["mcpServers"]["chrome-profile-6"]["args"][-1])
        self.assertEqual(launch.problems([{**row, "chrome": "Profile 9"}])[0].split(":")[1].strip()[:9], "no server")


class AccountRule(unittest.TestCase):
    """Accounts 3 and 4 are logged in and under their limits; System's order is 3, opus at medium."""

    # Walks a ruled flow: the account I set on System for a
    # model and effort is the one a launch naming no account takes.
    def test_a_launch_takes_the_account_i_set_on_system_for_its_model_and_effort(self):
        import accounts
        import finish
        import models
        import page
        dashboard = page.tool("sessions-dashboard")
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        folders = {a: os.path.join(root.name, f"acct{a}") for a in ("3", "4")}
        for d in folders.values():
            os.makedirs(d)
            with open(os.path.join(d, ".claude.json"), "w") as f:
                json.dump({"oauthAccount": {"accountUuid": f"u-{d[-1]}"}}, f)
        typed = []
        catalog = {"models": [{"id": "claude-opus-5-5", "family": "opus", "name": "Opus 5.5"},
                              {"id": "claude-fable-5-2", "family": "fable", "name": "Fable 5.2"}],
                   "latest": {"opus": "claude-opus-5-5", "fable": "claude-fable-5-2"}}
        for target, name, value in ((accounts, "ACCOUNTS", {a: {"folder": d} for a, d in folders.items()}),
                                    (accounts, "KNOWN", ["3", "4"]),
                                    (accounts, "RULE", os.path.join(root.name, "rule.json")),
                                    (accounts, "FILE", os.path.join(root.name, "order.json")),
                                    (accounts, "BANS", os.path.join(root.name, "bans.json")),
                                    (accounts, "model", lambda: "claude-opus-5-5"),
                                    (accounts, "effort", lambda: "medium"),
                                    (models, "catalog", lambda: catalog), (finish, "past", lambda a: False),
                                    (launch.panes, "CONFIG", {a: f"CLAUDE_CONFIG_DIR={d} " for a, d in folders.items()}),
                                    (launch.panes, "settle", lambda pane: None),
                                    (launch.panes, "say", lambda pane, line: typed.append(line) or True)):
            p = mock.patch.object(target, name, value)
            p.start()
            self.addCleanup(p.stop)

        def launched(**named) -> str:
            """The account in the boot line of one launch, its row naming only `named`."""
            row = {"uid": 1, "n": "31", "name": "docs", "message": "Go.", **named}
            launch.start(row, "pane-1")
            return next(a for a, d in folders.items() if f"CLAUDE_CONFIG_DIR={d} " in typed[-1])

        press = lambda **form: dashboard.take({k: [v] for k, v in form.items()})
        self.assertEqual(press(order="3"), "")
        # I set none: it takes the order's next.
        self.assertEqual(launched(), "3")
        # I set opus at medium on account 4: System's own model and effort follow it, and so does a row naming them.
        self.assertEqual(press(rule="opus", rule_effort="medium", rule_account="4"), "")
        self.assertEqual((launched(), launched(model="opus", effort="medium")), ("4", "4"))
        self.assertIn("--model claude-opus-5-5 --effort medium", typed[-2])
        # Any other model or effort still takes the order's next, and a named account always wins.
        self.assertEqual((launched(effort="high"), launched(model="fable"), launched(account="3")), ("3", "3", "3"))
        # A press on the filled account clears it.
        self.assertEqual(press(rule="opus", rule_effort="medium", rule_account=""), "")
        self.assertEqual(launched(), "3")
        # An account this Mac lacks is refused in a sentence, and nothing is saved.
        self.assertIn("refused", press(rule="opus", rule_effort="medium", rule_account="9"))
        self.assertEqual(accounts.rule(), {})
        # Account 4 past its limit gives way, ruled or named: to the order's next free one.
        self.assertEqual(press(rule="opus", rule_effort="medium", rule_account="4"), "")
        with mock.patch.object(finish, "past", lambda a: a == "4"):
            self.assertEqual((launched(), launched(account="4")), ("3", "3"))
            # With no order, the lowest free account stands in.
            os.remove(accounts.FILE)
            self.assertEqual((launched(), launched(account="4")), ("3", "3"))
        # None free: it launches there anyway.
        with mock.patch.object(finish, "past", lambda a: True):
            self.assertEqual(launched(), "4")


if __name__ == "__main__":
    unittest.main()
