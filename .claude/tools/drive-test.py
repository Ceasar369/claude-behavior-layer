#!/usr/bin/env python3
"""Check a plan's drive refuses to end on a red line, pauses at its points and keeps a stopped session's work."""

import importlib.util
import io
import json
import os
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import drive  # noqa: E402
import panes  # noqa: E402
import registry  # noqa: E402
import revision  # noqa: E402

spec = importlib.util.spec_from_file_location("drive_tool_test", os.path.join(HERE, "drive.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

STAMP = "%Y-%m-%dT%H:%M:%S"
LONG_AGO = "2026-01-01T00:00:00"


def fresh(test: unittest.TestCase) -> None:
    """TEST's folder and stand-ins, built again from nothing, inside one test."""
    test.doCleanups()
    test.setUp()


class FinishListTest(unittest.TestCase):
    """One mission, A1, its session stopped and its work kept; stage A closed before the take."""

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.seat = os.path.join(self.work.name, "90")
        os.makedirs(os.path.join(self.seat, "reports", "A1"))
        for p in (patch.object(registry, "WORK", self.work.name), patch.object(registry, "entries", return_value={}),
                  patch.object(registry, "claude_records", return_value={}),
                  patch.object(panes, "ids", return_value=set())):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.work.cleanup)
        open(os.path.join(self.seat, "reports", "A1", "transcript-91.md"), "w").close()
        with open(os.path.join(self.seat, "stages.json"), "w") as f:
            json.dump({"stages": [{"name": "A", "missions": [{"id": "A1", "name": "fix", "session": "91"}]}]}, f)
        with open(os.path.join(self.seat, "drive.json"), "w") as f:
            json.dump({"drive": "plan", "state": "running", "taken": time.strftime(STAMP),
                       "closed": {"A": LONG_AGO}}, f)

    def run_tool(self, verb, *keys, words=""):
        out = io.StringIO()
        with patch.object(sys, "argv", ["drive.py", verb, "90", *keys]), \
                patch.object(sys, "stdin", io.StringIO(words)), patch.object(sys, "stdout", out):
            tool.main()
        return out.getvalue()

    def holds(self):
        return tool.holds("90", drive.read("90"))

    # Guards: a drive of the plan ending with my finish lines still red, the end no longer
    # refusing while one is; the layer export also names its lines.
    def test_only_green_and_out_lines_release_the_end(self):
        self.run_tool("finish", words="A member signs up on band 00.\nImplemented and verified.\n")
        self.assertEqual(self.holds(), ["Finish line 1 is red: A member signs up on band 00.",
                                        "Finish line 2 is red: Implemented and verified."])
        # A fresh plan: green and out release the end, and the count leaves out uncounted.
        fresh(self)
        self.run_tool("finish", words="One.\nTwo.\nThree.")
        self.run_tool("green", "1", words="Its screenshot.")
        said = self.run_tool("out", "2", words="Not needed, I said so.")
        self.assertIn("1 · green · One. · Its screenshot.", said)
        self.assertIn("2 · out · Two. · Not needed, I said so.", said)
        self.assertIn("Finish list: 1 of 2 green.", said)
        self.assertEqual(self.holds(), ["Finish line 3 is red: Three."])
        # The end itself refuses while a line is red, and names it.
        out = io.StringIO()
        with patch.object(sys, "argv", ["drive.py", "end", "90"]), patch.object(sys, "stdout", out), \
                self.assertRaises(SystemExit) as refused:
            tool.main()
        self.assertEqual((refused.exception.code, out.getvalue()), (1, "Finish line 3 is red: Three.\n"))
        self.assertEqual(drive.read("90")["state"], "running")
        self.run_tool("green", "3", words="Its test output.")
        self.assertEqual(self.holds(), [])
        self.run_tool("end")
        self.assertEqual(drive.read("90")["state"], "ended")

    # Guards: a plan never closing on its Codex missions, which keep no transcript here.
    def test_a_plan_closes_on_an_outside_ais_report_and_on_a_claude_sessions_transcript_alone(self):
        work = os.path.join(self.seat, "reports", "A1")
        os.remove(os.path.join(work, "transcript-91.md"))
        os.makedirs(os.path.dirname(drive.summary("90", "A")), exist_ok=True)
        open(drive.summary("90", "A"), "w").close()
        with open(os.path.join(self.seat, "drive.json"), "w") as f:
            json.dump({"drive": "plan", "state": "running", "taken": LONG_AGO, "closed": {"A": time.strftime(STAMP)}}, f)
        unkept = ["A1's work is not in " + os.path.relpath(work, registry.ROOT) + "/."]
        for ai, report, holds in (("codex-1", False, unkept), ("", True, unkept), ("codex-1", True, [])):
            mission = {"id": "A1", "name": "fix", "session": "91", **({"ai": ai} if ai else {})}
            with open(os.path.join(self.seat, "stages.json"), "w") as f:
                json.dump({"stages": [{"name": "A", "missions": [mission]}]}, f)
            if report:
                open(os.path.join(work, "report.md"), "w").close()
            self.assertEqual(self.holds(), holds, (ai, report))
        self.run_tool("end")
        self.assertEqual(drive.read("90")["state"], "ended")


class PausePointTest(unittest.TestCase):
    """A plan on stand-ins: A1 and A2 in stage A, B1 in stage B needing both, a pause after A1 and stage A."""

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.seat = os.path.join(self.work.name, "90")
        os.makedirs(self.seat)
        self.gone = set()
        for p in (patch.object(registry, "WORK", self.work.name), patch.object(registry, "entries", return_value={}),
                  patch.object(registry, "claude_records", return_value={}),
                  patch.object(panes, "ids", return_value=set()),
                  patch.object(tool, "stages", self.stages),
                  patch.object(tool.needs_tool, "seen", lambda nn, p: (set(self.gone), set(self.gone)))):
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.work.cleanup)
        self.put("stages.json", {"stages": [
            {"name": "A", "missions": [{"id": "A1", "name": "one", "session": "91"},
                                       {"id": "A2", "name": "two", "session": "92"}]},
            {"name": "B", "missions": [{"id": "B1", "name": "three",
                                        "needs": [{"on": "A1", "result": "one"}, {"on": "A2", "result": "two"}]}]}]})
        self.put("drive.json", {"drive": "plan", "state": "running", "taken": time.strftime(STAMP), "closed": {}})

    def stages(self, nn):
        with open(os.path.join(self.seat, "stages.json")) as f:
            got = json.load(f)["stages"]
        return [(chr(65 + i), [(m, m["id"] in self.gone) for m in s["missions"]]) for i, s in enumerate(got)]

    def put(self, name, got):
        with open(os.path.join(self.seat, name), "w") as f:
            json.dump(got, f)

    def kept(self, mid, number):
        os.makedirs(os.path.join(self.seat, "reports", mid), exist_ok=True)
        open(os.path.join(self.seat, "reports", mid, f"transcript-{number}.md"), "w").close()

    def run_tool(self, verb, *keys, words=""):
        """What the verb printed; self.code holds 0 when it returned, PAUSED at a pause point."""
        out, self.code = io.StringIO(), 0
        with patch.object(sys, "argv", ["drive.py", verb, "90", *keys]), \
                patch.object(sys, "stdin", io.StringIO(words)), patch.object(sys, "stdout", out):
            try:
                tool.main()
            except SystemExit as e:
                if not isinstance(e.code, int):
                    raise
                self.code = e.code
        return out.getvalue()

    # Guards: a drive running past a pause point I set, launching work while I am away.
    def test_a_drive_pauses_at_each_point_and_resumes_exactly_there(self):
        self.assertIn("Pause points: after stage A, after A1.", self.run_tool("point", "A", "A1"))
        said = self.run_tool("show")
        self.assertNotIn("Pause point reached", said)
        self.assertEqual(self.code, 0)
        # A1's work is kept: the drive pauses there, and launches nothing.
        self.kept("A1", "91")
        said = self.run_tool("show")
        self.assertEqual(self.code, drive.PAUSED)
        self.assertIn("Pause point reached: after A1. Nothing new launches.", said)
        self.assertIn("Finished: A1. Look at", said)
        self.assertIn('Next: nothing launches or stops until "Resume the drive."', said)
        self.assertEqual(drive.read("90")["state"], "paused")
        self.assertNotIn("launch B1", self.run_tool("show"))
        self.assertEqual(self.code, 0)
        # Resumed, it goes on from there: A1 stopped, A2 still runs, and A1 never pauses it again.
        self.gone.add("A1")
        said = self.run_tool("resume")
        self.assertNotIn("Pause point reached", said)
        self.assertEqual(self.code, 0)
        # A2 runs on seat 92: every line names it mission A2, never 92.
        self.assertIn("It runs mission A2.", said)
        self.assertIn("then wait on mission A2.", said)
        self.assertNotIn("92", said)
        # Stage A stops and closes: the drive pauses there, and B1, though
        # both its needs stopped, waits on the pause.
        self.gone |= {"A1", "A2"}
        self.kept("A2", "92")
        said = self.run_tool("close", "A", words="A1 and A2 wrote their files.")
        self.assertEqual(self.code, drive.PAUSED)
        self.assertIn("Pause point reached: after stage A. Nothing new launches.", said)
        self.assertIn("Finished: A1, A2.", said)
        self.assertNotIn("launch B1", said)
        said = self.run_tool("resume")
        self.assertIn("then launch B1 while a seat is free: write its mission, queue it, fire the launch page.",
                      said)
        self.assertEqual(drive.read("90")["passed"], ["A1", "A"])


class BatchTest(PausePointTest):
    """Team lead 90's stages, driven by 03, whose thinker is 06."""

    def setUp(self):
        super().setUp()
        self.held = {"03": {"number": "03", "session_id": "sid-03"}, "90": {"number": "90", "session_id": "sid-90"}}
        p = patch.object(registry, "entries", side_effect=lambda: self.held)
        p.start()
        self.addCleanup(p.stop)
        for nn, got in (("90", drive.driven_by("03")), ("03", {"thinker": "06"})):
            os.makedirs(os.path.join(self.work.name, nn, "drive"))
            with open(os.path.join(self.work.name, nn, "drive", "drive.json"), "w") as f:
                json.dump(got, f)

    # Guards: a team's news typed into a new, unrelated session that took its stopped driver's number.
    def test_a_new_session_on_the_drivers_number_drives_nothing(self):
        self.assertEqual((drive.driver("90"), drive.thinker("90")), ("03", "06"))
        self.held["03"] = {"number": "03", "session_id": "sid-new-03"}
        self.assertEqual((drive.driver("90"), drive.thinker("90")), ("", ""))

    # Guards: a stopped team's seat, taken by a new session, still counted as its old driver's team.
    def test_a_new_session_on_a_teams_seat_is_no_team_of_its_driver(self):
        with open(os.path.join(self.work.name, "03", registry.TEAMS), "w") as f:
            json.dump({"teams": [{"seat": "90", "name": "t", "session": "sid-90"}]}, f)
        self.assertEqual(registry.driver_of("90"), "03")
        self.held["90"] = {"number": "90", "session_id": "sid-new-90"}
        self.assertEqual(registry.driver_of("90"), "")

    test_a_drive_pauses_at_each_point_and_resumes_exactly_there = None

    def text(self, name):
        with open(os.path.join(self.seat, "points", name)) as f:
            return f.read()

    # Guards: finished missions each nudging the thinker alone, many times an hour.
    # A point from a closed stage goes up at the next close; batch refuses a mission outside the plan, or no words.
    def test_finished_missions_points_go_up_as_one_batch_at_each_close(self):
        for keys, words in ((("Z9",), "x"), (("A1",), " ")):
            with self.assertRaises(SystemExit):
                self.run_raw("batch", *keys, words=words)
        said = self.run_tool("batch", "A1", words="A stale line in the-rows.md.")
        self.assertIn("points/waiting.md", said)
        self.assertNotIn("type into", said)
        self.run_tool("batch", "A2", words="One stand-in, the trial's length.")
        # Each stage's close is the one moment they go up, all together.
        self.gone |= {"A1", "A2"}
        said = self.run_tool("close", "A", words="Both wrote their files.")
        self.assertIn("type into session 06's pane, with `session-message`, that stage A's points wait in "
                      , said)
        self.assertIn("/90/points/A.md", said.replace(os.sep, "/"))
        self.assertEqual(self.text("A.md"), "## A1\n\nA stale line in the-rows.md.\n\n"
                                            "## A2\n\nOne stand-in, the trial's length.\n\n")
        self.assertFalse(os.path.exists(os.path.join(self.seat, "points", "waiting.md")))
        self.run_tool("batch", "A1", words="Found later.")
        self.gone.add("B1")
        self.assertIn("stage B's points", self.run_tool("close", "B", words="Third."))
        self.assertIn("## A1\n\nFound later.", self.text("B.md"))

    # Guards: a close with no point typing into the thinker's pane; a lead with no thinker
    # losing its points, or typing anyway.
    def test_no_point_or_no_thinker_types_nothing(self):
        self.gone |= {"A1", "A2"}
        said = self.run_tool("close", "A", words="Both wrote their files.")
        self.assertNotIn("session 06", said)
        fresh(self)
        os.remove(os.path.join(self.seat, "drive", "drive.json"))
        self.run_tool("batch", "A1", words="A stale line.")
        self.gone |= {"A1", "A2"}
        said = self.run_tool("close", "A", words="Both.")
        self.assertNotIn("points wait", said)
        self.assertIn("Points kept in", said)

    def run_raw(self, verb, *keys, words=""):
        with patch.object(sys, "argv", ["drive.py", verb, "90", *keys]), \
                patch.object(sys, "stdin", io.StringIO(words)), patch.object(sys, "stdout", io.StringIO()):
            tool.main()


class KeepTest(unittest.TestCase):
    """A made-up seat's folder, kept for its team lead's mission A1."""

    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        for p in (patch.object(registry, "WORK", self.work.name),
                  patch.object(drive.transcripts, "copy", return_value=False)):
            p.start()
            self.addCleanup(p.stop)
        self.put("report.md", "Done.")

    def put(self, rel, text="x"):
        path = os.path.join(registry.folder("91"), rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def kept(self, named=None):
        drive.keep("90", "A1", "91", named)
        dst = drive.report("90", "A1")
        return sorted(os.path.relpath(os.path.join(b, n), dst) for b, _, ns in os.walk(dst) for n in ns)

    def several(self):
        """A closed folder of several files, its conversation copied as transcripts.copy writes one."""
        for rel in ("notes/plan.md", "waves/1.md", "playwright/page-1.png", "shot.png", "lessons.md",
                    "record.json"):
            self.put(rel)

        def copy(number, out):
            with open(out, "w") as f:
                f.write("Transcript")
            return True
        p = patch.object(drive.transcripts, "copy", side_effect=copy)
        p.start()
        self.addCleanup(p.stop)

    # Guards: a close naming a file outside the closed folder, missing, or with no reason, keeping it anyway;
    # every close copying its folder whole, hundreds of megabytes;
    # a file the next session needs, lost because its closer could not name it;
    # a flow's looks pictures gone from my Screenshots tab, or a closed team's plan from the Teams page.
    def test_keep_holds_the_report_the_transcript_and_each_file_with_its_reason(self):
        said = drive.named(["report.md: x", "lessons.md:", "../90/drive.json: mine", "gone.md: no"])
        self.assertEqual(drive.unkept("91", said), ["`lessons.md` names no reason",
                                                    "`../90/drive.json` is outside its folder",
                                                    "`gone.md` is not in its folder"])
        self.several()
        self.assertEqual(self.kept(), ["report.md", "transcript-91.md"])
        fresh(self)
        self.several()
        why = "Handover: session 92 resumes from these lessons."
        self.assertEqual(self.kept({"lessons.md": why}),
                         [drive.KEPT, "lessons.md", "report.md", "transcript-91.md"])
        with open(os.path.join(drive.report("90", "A1"), drive.KEPT)) as f:
            self.assertIn(f"`lessons.md` · {why}", f.read())
        fresh(self)
        self.put("notes/plan.md")
        self.put("lookser/a.png")
        self.put("looks/sign-up/form/review-open-1500.png")
        self.put("stages.json", "{}")
        self.put("missions/A1/A1.md")
        self.assertEqual(self.kept(), [drive.KEPT, "looks/sign-up/form/review-open-1500.png",
                                       "missions/A1/A1.md", "report.md", "stages.json"])
        with open(os.path.join(drive.report("90", "A1"), drive.KEPT)) as f:
            self.assertEqual(f.read().splitlines(), [f"- `{p}` · {w}" for p, w in drive.STANDING.items()])


# What a lead names on each launch: a model and an effort. Its account is System's at launch.
CHOSEN = {"model": "haiku", "effort": "low"}


class TeamsTest(unittest.TestCase):
    """A drive over teams: its takes, its pause before a team, its end on its thinker's word, its revision."""

    def setUp(self):
        import accounts
        import page
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        work = os.path.join(self.root.name, ".claude", "state", "sessions")
        os.makedirs(os.path.join(work, "05"))
        for p in (patch.object(registry, "ROOT", self.root.name), patch.object(registry, "WORK", work),
                  patch.object(accounts, "KNOWN", ["1", "2"]), patch.object(accounts, "bans", lambda: {}),
                  patch.object(registry, "entries", side_effect=lambda: self.held),
                  patch.object(registry, "claude_records", return_value={}),
                  patch.object(page, "colours", side_effect=lambda: {
                      n: ("green", "", r["title"][3:]) for n, r in self.held.items()})):
            p.start()
            self.addCleanup(p.stop)
        self.held = {}

    def put(self, rel: str, body) -> None:
        p = os.path.join(self.root.name, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(body if isinstance(body, str) else json.dumps(body))

    def seat(self, nn: str, title: str) -> None:
        self.held[nn] = {"number": nn, "title": f"{nn}-{title}", "session_id": f"sid-{nn}"}
        self.put(f".claude/state/sessions/{nn}/record.json", self.held[nn])

    def mission(self, at: str, mid: str, name: str) -> dict:
        self.put(f"{at}/missions/{mid}-{name}.md", f"# {mid} — {name}\n\nWrite out.txt.\n")
        self.put(f"{at}/missions/{mid}-objectives.md", f"# {mid} · objectives\n\n- [ ] out.txt exists\n")
        return {"id": mid, "name": name, "file": f"{at}/missions/{mid}-{name}.md", **CHOSEN}

    def written(self, seat: str = "50") -> str:
        """Thinker 05's plan of team SEAT, two missions, nothing launched. Its folder."""
        at = f".claude/state/sessions/05/drive/{seat}"
        ms = [self.mission(at, "A1", "one"), self.mission(at, "A2", "two")]
        self.put(f"{at}/stages.json", {"stages": [{"name": "Stage A", "missions": ms}],
                                       "finish": [{"line": "Done. Run: `true` → nothing", "state": "red"}]})
        self.put(f"{at}/launch.json", {"rows": [{"mission": m["id"], "name": m["name"], "message": "Go.", **CHOSEN}
                                                for m in ms]})
        self.put(".claude/state/sessions/05/teams.json", {"teams": [{"seat": seat, "name": "late team", **CHOSEN}]})
        return at

    def run_tool(self, *argv):
        out, code = io.StringIO(), 0
        with patch.object(sys, "argv", ["drive.py", *argv]), patch.object(sys, "stdout", out):
            try:
                tool.main()
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else 1
                out.write("" if isinstance(e.code, int) else str(e.code))
        return out.getvalue(), code

    def word(self, dd: str, mm: str) -> None:
        """Thinker MM's word ending the drive, typed into driver DD's pane, now."""
        import datetime
        path = os.path.join(self.root.name, f"sid-{dd}.jsonl")
        at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        with open(path, "a") as f:
            f.write(json.dumps({"type": "user", "uuid": f"w{dd}", "timestamp": at, "message": {
                "role": "user", "content": tool.ENDS.format(mm)}}) + "\n")
        self.held[dd]["transcript"] = path

    def rows(self, rows: dict) -> None:
        p = os.path.join(drive.home("05"), "revision.json")
        with open(p) as f:
            r = json.load(f)
        self.put(os.path.relpath(p, self.root.name), {**r, "missions": rows})

    # Guards: a prepared drive's plan lost or half moved from its thinker to its driver; a team's row naming the
    # old skill; a driver ending its drive before its thinker's word.
    def test_take_tells_a_drivers_take_from_a_teams_and_the_end_waits_on_its_thinker(self):
        self.written()
        for n, title in (("05", "thinker"), ("30", "driver"), ("50", "lead")):
            self.seat(n, title)
        said, code = self.run_tool("take", "30", "05")
        self.assertEqual(code, 0, said)
        self.assertIn("Session 30 drives 1 team, prepared by session 05, its thinker.", said)
        self.assertFalse(os.path.exists(os.path.join(registry.folder("05"), "drive")))
        with open(os.path.join(registry.folder("30"), "drive", "50", "missions", "A1-one.md")) as f:
            self.assertIn("Write out.txt.", f.read())
        self.assertEqual(drive.record("30").get("thinker"), "05")
        said, code = self.run_tool("row", "30", "50")
        self.assertEqual(code, 0, said)
        with open(os.path.join(registry.folder("30"), "launch.json")) as f:
            self.assertEqual(json.load(f)["rows"][0]["message"], "/team-drive take 30")
        said, code = self.run_tool("take", "50", "30")
        self.assertEqual(code, 0, said)
        self.assertIn("Team 50 holds its plan: 1 stages, 2 missions.", said)
        self.assertEqual((tool.driver("50"), drive.thinker("50")), ("30", "05"))
        said, code = self.run_tool("end", "30")
        self.assertEqual(code, 1)
        self.assertIn("Refused: session 05, its thinker, has not ended the drive.", said)
        self.word("30", "05")
        said, code = self.run_tool("end", "30")
        self.assertEqual(code, 0, said)
        self.assertIn("Session 30's drive ended.", said)
        self.assertEqual(drive.record("30"), {})

    # Guards: a pause before a team launching it anyway, or holding it after my resume.
    def test_a_pause_before_a_team_holds_its_row_until_resumed(self):
        self.written()
        self.put(".claude/state/sessions/05/teams.json", {"teams": [{"seat": "50", "name": "late", "pause": True,
                                                                     **CHOSEN}]})
        self.put(".claude/state/sessions/05/drive/drive.json", {"state": "running"})
        said, code = self.run_tool("row", "05", "50")
        self.assertEqual(code, drive.PAUSED, said)
        self.assertIn("Pause point reached: before team 50 launches.", said)
        self.assertTrue(drive.held("05"))
        self.assertIn("The drive is paused before team 50", self.run_tool("row", "05", "50")[0])
        said, code = self.run_tool("resume", "05")
        self.assertIn("Resumed. Next: `python3 .claude/tools/drive.py row 05 50`", said)
        said, code = self.run_tool("row", "05", "50")
        self.assertEqual(code, 0, said)

    # Guards: a revision closed on a mission nobody read, or one edited and never proven; a revision opened beside
    # a running drive refused, or holding back missions it spares; my giving up lifting a plan a driver took.
    def test_plan_99s_revision_holds_its_changed_mission_and_closes_on_three_proofs(self):
        at = self.written("99")
        for n, title in (("05", "thinker"), ("30", "driver"), ("99", "lead")):
            self.seat(n, title)
        said, code = self.run_tool("revise", "05")
        self.assertEqual(code, 0, said)
        self.assertNotIn("Study only", said)
        # A copy lifts before any driver takes the plan.
        self.put(f"{at}/missions/A1-one.md", "# A1 — one\n\nEdited.\n")
        said, code = self.run_tool("unrevise", "05")
        self.assertEqual(code, 0, said)
        with open(os.path.join(self.root.name, at, "missions", "A1-one.md")) as f:
            self.assertIn("Write out.txt.", f.read())
        # Opened again, a driver takes the plan, and the revision runs beside its drive.
        self.run_tool("revise", "05")
        self.assertEqual(self.run_tool("take", "30", "05")[1], 0)
        self.assertEqual(self.run_tool("take", "99", "30")[1], 0)
        self.rows({"99-A1": {"verdict": "unchanged", "line": "It names no changed rule."},
                   "99-A2": {"verdict": "edited", "line": "Rule 1, its first sentence."}})
        with open(os.path.join(registry.folder("99"), "stages.json")) as f:
            plan = json.load(f)
        self.assertEqual(sorted(revision.holds("99", plan)), ["A2"])
        self.assertIn("Refused: session 05's plan is driven, by session 30.", self.run_tool("unrevise", "05")[0])
        said, code = self.run_tool("revised", "05")
        self.assertEqual(code, 1)
        self.assertIn("Every mission holds its verdict: holds.", said)
        self.assertIn("Every changed mission is proven: fails.", said)
        self.rows({"99-A1": {"verdict": "unchanged", "line": "It names no changed rule."},
                   "99-A2": {"verdict": "edited", "line": "Rule 1.", "proof": "Read again: it holds."}})
        said, code = self.run_tool("revised", "05")
        self.assertEqual(code, 0, said)
        self.assertIn("The plan's check holds: holds.", said)
        self.assertEqual(revision.holds("99", plan), {})
        closed = revision.record("05")
        self.assertEqual(closed["state"], "closed")
        self.assertRegex(closed["closed"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d$")
        # The next revision studies only what changed since that close.
        said, code = self.run_tool("revise", "05")
        self.assertIn(f"Study only what changed since {closed['closed']}", said)
        self.assertEqual(revision.record("05")["since"], closed["closed"])


if __name__ == "__main__":
    unittest.main()
