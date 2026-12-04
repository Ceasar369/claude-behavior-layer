#!/usr/bin/env python3
"""Check the autonomous drive's refusals to end, its pause before a team, its moved plan, its plan's revision and my
advisor's list, on a made-up repository of its own, never a real seat."""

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
import accounts  # noqa: E402
import drive  # noqa: E402
import finish  # noqa: E402
import launch  # noqa: E402
import page  # noqa: E402
import registry  # noqa: E402
import revision  # noqa: E402

spec = importlib.util.spec_from_file_location("autonomous_drive_tool_test", os.path.join(HERE, "autonomous-drive.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

RUN = "  Run: `test -f out.txt` → prints nothing, exit 0\n"
# What a lead names on each launch: a model and an effort. Its account is System's at launch.
CHOSEN = {"model": "haiku", "effort": "low"}


class AutonomousDriveTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        work = os.path.join(self.root.name, ".claude", "state", "sessions")
        state = os.path.join(self.root.name, ".claude", "state", "finish")
        os.makedirs(os.path.join(work, "05"))
        os.makedirs(state)
        soon = int(time.time()) + 3600
        for a, pct in (("1", 40), ("2", 100), ("3", 10)):
            with open(os.path.join(state, f"limits-{a}.json"), "w") as f:
                json.dump({"five_hour": {"used_percentage": pct, "resets_at": soon},
                           "seven_day": {"used_percentage": pct // 2, "resets_at": soon},
                           "seven_day_opus": {"used_percentage": 5, "resets_at": soon}}, f)
        for p in (patch.object(registry, "ROOT", self.root.name), patch.object(registry, "WORK", work),
                  patch.object(finish, "STATE", state), patch.object(accounts, "KNOWN", ["1", "2", "3", "4"]),
                  patch.object(accounts, "read", lambda: {"order": ["2", "1"], "next": 0}),
                  patch.object(accounts, "pinned", lambda a: "sonnet" if a == "3" else ""),
                  patch.object(accounts, "model", lambda: "haiku"),
                  # The made-up sessions, never this Mac's: each running one is green.
                  patch.object(registry, "entries", side_effect=lambda: self.held),
                  patch.object(registry, "claude_records", return_value={}),
                  patch.object(page, "colours", side_effect=lambda: {
                      n: ("green" if n in self.running else "grey", "", r["title"][3:]) for n, r in self.held.items()})):
            p.start()
            self.addCleanup(p.stop)
        self.held, self.running = {}, set()

    def seat(self, nn: str, title: str, by: str = "") -> None:
        """Session NN, claimed and running, as its record names it: BY launched it."""
        self.held[nn] = {"number": nn, "title": f"{nn}-{title}", "session_id": f"sid-{nn}", **({"by": by} if by else {})}
        self.put(f".claude/state/sessions/{nn}/record.json", self.held[nn])
        self.running.add(nn)

    def advising(self, nn: str) -> list:
        """Advisor NN's list, as kept, lowest first."""
        return sorted(page.tool("advisor-page").listing(nn))

    def a_drive(self) -> None:
        """Thinker 05's drive of team 50, whose mission is session 51: driver 30,
        whose row advisor 07 readied, takes it, then lead 50 takes its plan."""
        at = ".claude/state/sessions/05/autonomous-drive/50"
        self.plan(at, [[{**self.mission(at, "A1", "one"), "session": "51"}]])
        self.put(".claude/state/sessions/05/teams.json", {"teams": [{"seat": "50", "name": "late team", **CHOSEN}]})
        for n, title in (("05", "thinker"), ("30", "driver"), ("50", "lead"), ("51", "mission")):
            self.seat(n, title, by="07" if n == "30" else "")

    # ----- a row of teams with no driver -----
    def a_row(self) -> str:
        """Driver 03's drive of teams 40 and 50, prepared by 05 and answered by 06. Team 30 runs, launched by it.
        Returns team 40's plan folder."""
        for s in ("40", "50"):
            at = f".claude/state/sessions/03/autonomous-drive/{s}"
            self.plan(at, [[self.mission(at, "A1", "one", body=f"# A1\n\nRead `{at}/missions/A1-objectives.md`.\n"
                                                        "And `.claude/state/sessions/03/autonomous-drive/40/stages.json`.\n")]])
        self.put(".claude/state/sessions/03/autonomous-drive/night.md", "`.claude/state/sessions/03/autonomous-drive/40/`")
        self.put(".claude/state/sessions/03/autonomous-drive/drive.json",
                 {"state": "running", "thinker": "05", "answers": "06"})
        red = [{"line": "Green. Run: `true` → nothing", "state": "red"}]
        self.put(".claude/state/sessions/03/teams.json", {"teams": [
            {"seat": "30", "name": "one", **CHOSEN},
            {"seat": "40", "name": "two", "launch": [{**red[0], "state": "green"}], **CHOSEN},
            {"seat": "50", "name": "three", "launch": red, **CHOSEN}]})
        self.put(".claude/state/sessions/30/autonomous-drive/drive.json", {"by": "03", "started": "x"})
        for n, title in (("01", "advisor"), ("03", "driver"), ("05", "writer"), ("06", "thinker"), ("30", "lead")):
            self.seat(n, title)
        return ".claude/state/sessions/03/autonomous-drive/40"

    def chained(self) -> None:
        self.a_row()
        self.assertEqual(self.run_tool("chain", "01", "03")[1], 0)
        for s in ("40", "50"):
            said, code = self.run_tool("seat", "01", s)
            self.assertEqual(code, 0, said)

    def test_my_advisors_seat_takes_a_row_of_teams_and_nobody_drives_it(self):
        self.a_row()
        said, code = self.run_tool("chain", "01", "03")
        self.assertEqual(code, 0, said)
        self.assertEqual(drive.thinker("30"), "06")
        self.assertEqual(tool.driver("30"), "01")
        self.assertFalse(launch.driver("01"))
        self.assertFalse(os.path.exists(os.path.join(registry.folder("03"), "teams.json")))
        self.assertFalse(os.path.exists(tool.home("03")))
        with open(os.path.join(tool.home("01"), "night.md")) as f:
            self.assertEqual(f.read(), "`.claude/state/sessions/01/autonomous-drive/40/`")

    def test_a_teams_plan_sits_in_its_own_seat_and_a_claim_keeps_it(self):
        self.chained()
        folder = registry.folder("40")
        with open(os.path.join(folder, "missions", "A1-one.md")) as f:
            self.assertIn(".claude/state/sessions/40/missions/A1-objectives.md", f.read())
        # What another team's plan, and the record, said of its old place now says this one.
        with open(os.path.join(registry.folder("50"), "missions", "A1-one.md")) as f:
            self.assertIn(".claude/state/sessions/40/stages.json", f.read())
        with open(os.path.join(tool.home("01"), "night.md")) as f:
            self.assertEqual(f.read(), "`.claude/state/sessions/40/`")
        # Nothing hands the number out, sweeps it, or calls the plan work a claim must refuse.
        self.assertFalse(registry.free("40", self.held))
        self.assertEqual(registry.work("40"), [])
        registry.clear("40")
        registry.remove("40")
        self.assertTrue(os.path.isfile(os.path.join(folder, "stages.json")))
        # Run again, it changes nothing.
        self.assertIn("already sits", self.run_tool("seat", "01", "40")[0])

    def test_a_team_takes_the_plan_waiting_in_its_seat(self):
        self.chained()
        self.seat("40", "lead")
        said, code = self.run_tool("take", "40", "01")
        self.assertEqual(code, 0, said)
        self.assertEqual(registry.planned("40"), "")
        self.assertEqual(drive.thinker("40"), "06")
        self.assertTrue(registry.work("40"))

    def test_the_first_teams_row_waits_on_my_advisors_page(self):
        self.chained()
        said, code = self.run_tool("row", "01", "40")
        self.assertEqual(code, 0, said)
        with open(os.path.join(registry.folder("01"), "launch.json")) as f:
            self.assertEqual(json.load(f)["rows"][0]["message"], "/autonomous-drive take 01")

    def test_a_lead_names_the_next_teams_red_lines_then_puts_its_row_on_its_own_page(self):
        self.chained()
        self.seat("40", "lead")
        self.run_tool("take", "40", "01")
        said, code = self.run_tool("next", "40")
        self.assertEqual(code, 1)
        self.assertIn("1. Green. Run: `true`", said)
        self.assertIn("teams.py green 01 50 K", said)
        with open(os.path.join(registry.folder("01"), "teams.json")) as f:
            p = json.load(f)
        p["teams"][2]["launch"][0]["state"] = "green"
        self.put(".claude/state/sessions/01/teams.json", p)
        # Its own missions all launched by its push: its page holds no row.
        self.put(".claude/state/sessions/40/launch.json", {"rows": []})
        said, code = self.run_tool("next", "40")
        self.assertEqual(code, 0, said)
        self.assertIn("schedule.py fire 40", said)
        with open(os.path.join(registry.folder("40"), "launch.json")) as f:
            self.assertIn({"n": "50", "name": "three", "message": "/autonomous-drive take 01", **CHOSEN},
                          [{k: r.get(k) for k in ("n", "name", "message", *CHOSEN)} for r in json.load(f)["rows"]])

    # Guards: a lead under a driver, or of no row, launches no team.
    def test_next_refuses_a_lead_of_no_row(self):
        self.a_row()
        said, code = self.run_tool("next", "30")
        self.assertEqual(code, 1)
        self.assertIn("no team of a row", said)

    # Guards: a pause point before the next team still holds it.
    def test_a_pause_point_holds_the_next_team(self):
        self.chained()
        self.seat("40", "lead")
        self.run_tool("take", "40", "01")
        with open(os.path.join(registry.folder("01"), "teams.json")) as f:
            p = json.load(f)
        p["teams"][2]["launch"][0]["state"], p["teams"][2]["pause"] = "green", True
        self.put(".claude/state/sessions/01/teams.json", p)
        self.assertEqual(self.run_tool("next", "40")[1], drive.PAUSED)
        self.assertTrue(drive.held("40"))

    # Guards: a drive's end removing, unseen, a session I put on my advisor's list myself.
    def test_end_removes_what_the_drive_added_and_keeps_what_i_named(self):
        self.a_drive()
        self.seat("07", "advisor")
        self.seat("12", "mine")
        page.tool("advisor-page").keep_list("07", ["05", "12"])
        self.run_tool("drive", "30", "05")
        self.run_tool("take", "50", "30")
        self.assertEqual(self.advising("07"), ["05", "12", "30", "50"])
        # A lead ending its own team's drive leaves the list as it stands.
        self.run_tool("end", "50")
        self.assertEqual(self.advising("07"), ["05", "12", "30", "50"])
        self.word("30", "05")
        said, code = self.run_tool("end", "30")
        self.assertEqual(code, 0, said)
        self.assertEqual(self.advising("07"), ["05", "12"])

    def word(self, dd: str, mm: str, at: str = "", line: str = "") -> None:
        """Thinker MM's word, typed into driver DD's pane: its transcript holds
        the line, at AT, or now."""
        import datetime
        path = os.path.join(self.root.name, f"sid-{dd}.jsonl")
        at = at or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        with open(path, "a") as f:
            f.write(json.dumps({"type": "user", "uuid": f"w{dd}", "timestamp": at, "message": {
                "role": "user", "content": line or tool.ENDS.format(mm) + " Team 50 finished."}}) + "\n")
        self.held.setdefault(dd, {"number": dd})["transcript"] = path

    # Guards: a drive ending while it still drives a session, left running with nobody watching it.
    def test_end_refuses_while_a_driven_session_runs(self):
        self.a_drive()
        self.run_tool("drive", "30", "05")
        self.seat("03", "e6-extra")
        self.put(".claude/state/sessions/30/driving.json", {"03": {"topic": "", "taken": "2026-11-22T13:00:00",
                                                                       "session": "sid-03"}})
        self.word("30", "05")
        said, code = self.run_tool("end", "30")
        self.assertEqual(code, 1, said)
        self.assertIn("Refused: session 30 still drives session 03. Close it first, through `/close-session 03`. "
                      "The drive goes on.", said)
        self.assertEqual(drive.autonomous("30").get("state"), "running")
        # Closed, it lets the drive end.
        os.remove(os.path.join(registry.folder("30"), "driving.json"))
        said, code = self.run_tool("end", "30")
        self.assertEqual(code, 0, said)

    # Guards: 3 December: thinker 05 stood by, 06 answered in its place, and the drive still named 05 to each lead.
    def test_a_drives_new_thinker_is_named_to_its_leads(self):
        self.a_drive()
        self.run_tool("drive", "30", "05")
        self.run_tool("take", "50", "30")
        self.assertEqual(drive.thinker("50"), "05")
        self.seat("06", "standby")
        said, code = self.run_tool("thinker", "30", "06")
        self.assertEqual(code, 0, said)
        self.assertIn("Session 06 is session 30's thinker now, in place of session 05.", said)
        self.assertEqual(drive.thinker("50"), "06")
        self.assertIn("Session 06 is session 50's thinker.", self.run_tool("thinker", "50")[0])
        self.assertIn("Session 30 has no thinker.", self.run_tool("thinker", "30")[0])
        # The plan's writer stays named: an open revision is read in its folder.
        self.assertEqual(drive.autonomous("30")["thinker"], "05")
        self.assertEqual(drive.autonomous("30").get("state"), "running")
        # Its end now takes the new thinker's word, never the old one's.
        self.word("30", "05")
        self.assertEqual(self.run_tool("end", "30")[1], 1)
        self.word("30", "06")
        self.assertEqual(self.run_tool("end", "30")[1], 0)

    def test_a_new_thinker_is_refused_where_none_is_or_its_seat_is_unclaimed(self):
        self.a_drive()
        self.run_tool("drive", "30", "05")
        self.assertEqual(self.run_tool("thinker", "30", "44")[1], 1)
        self.assertEqual(drive.autonomous("30").get("thinker"), "05")
        self.assertEqual(self.run_tool("thinker", "05", "30")[1], 1)

    # Guards: a driver ending its drive before its thinker's word, leaving the work unfinished.
    def test_end_refuses_before_its_thinkers_word(self):
        self.a_drive()
        self.run_tool("drive", "30", "05")
        said, code = self.run_tool("end", "30")
        self.assertEqual(code, 1, said)
        self.assertIn("Refused: session 05, its thinker, has not ended the drive. Wait for its line "
                      "\"Session 05, my thinker, ends the drive.\" in your pane. The drive goes on.", said)
        self.assertEqual(drive.autonomous("30").get("state"), "running")
        # Neither a word from before the drive started, nor another seat's, nor other words count.
        self.word("30", "05", at="2026-01-01T00:00:00.000Z")
        self.word("30", "05", line="Session 07, my thinker, ends the drive.")
        self.word("30", "05", line="Session 05, my thinker, reports that the drive may end soon.")
        self.assertEqual(self.run_tool("end", "30")[1], 1)
        self.word("30", "05")
        said, code = self.run_tool("end", "30")
        self.assertEqual(code, 0, said)
        self.assertIn("Session 30's autonomous drive ended.", said)

    def put(self, rel: str, body) -> None:
        p = os.path.join(self.root.name, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f:
            f.write(body if isinstance(body, str) else json.dumps(body))

    def mission(self, at: str, mid: str, name: str, body: str = "") -> dict:
        folder = f"{at}/missions"
        self.put(f"{folder}/{mid}-{name}.md", body or f"# {mid} — {name}\n\nWrite out.txt.\n")
        self.put(f"{folder}/{mid}-objectives.md", f"# {mid} — {name} · objectives\n\n- [ ] out.txt exists\n" + RUN)
        return {"id": mid, "name": name, "file": f"{folder}/{mid}-{name}.md", **CHOSEN}

    def plan(self, at: str, stages: list) -> None:
        """The plan, and its launch page: a row per mission, naming what its entry names."""
        self.put(f"{at}/stages.json", {"stages": [{"name": f"Stage {chr(65 + i)}", "missions": ms}
                                                  for i, ms in enumerate(stages)],
                                       "finish": [{"line": "Done. Run: `test -f out.txt` → exit 0", "state": "red"}]})
        self.put(f"{at}/launch.json", {"rows": [
            {"mission": m["id"], "name": m["name"], "message": "Go.",
             **{k: m[k] for k in ("account", "model", "effort") if m.get(k)}}
            for ms in stages for m in ms]})

    def run_tool(self, *argv):
        out = io.StringIO()
        code = 0
        with patch.object(sys, "argv", ["autonomous-drive.py", *argv]), patch.object(sys, "stdout", out):
            try:
                tool.main()
            except SystemExit as e:
                code = e.code if isinstance(e.code, int) else 1
                out.write(str(e.code) if not isinstance(e.code, int) else "")
        return out.getvalue(), code

    # Guards: a prepared drive's plan lost or half moved from its thinker to its driver.
    def test_a_driver_takes_the_whole_drive_its_thinker_prepared(self):
        at = ".claude/state/sessions/05/autonomous-drive/50"
        m = self.mission(at, "A1", "one", body=f"# A1 — one\n\nYour objectives are in `{at}/missions/A1-objectives.md`.\n")
        self.plan(at, [[m]])
        self.put(".claude/state/sessions/05/teams.json", {"teams": [{"seat": "50", "name": "late team", **CHOSEN}]})
        os.makedirs(registry.folder("30"))
        said, code = self.run_tool("drive", "30", "05")
        self.assertEqual(code, 1)
        self.assertIn("Seat 30 is not claimed yet.", said)
        self.put(".claude/state/sessions/30/record.json", {"number": "30"})
        said, code = self.run_tool("drive", "30", "05")
        self.assertEqual(code, 0, said)
        self.assertIn("Session 30 drives 1 team, prepared by session 05, its thinker.", said)
        self.assertFalse(os.path.exists(os.path.join(registry.folder("05"), "teams.json")))
        self.assertFalse(os.path.exists(os.path.join(registry.folder("05"), "autonomous-drive")))
        with open(os.path.join(registry.folder("30"), "autonomous-drive", "50", "missions", "A1-one.md")) as f:
            self.assertIn(".claude/state/sessions/30/autonomous-drive/50/missions/A1-objectives.md", f.read())
        self.assertEqual(drive.autonomous("30").get("thinker"), "05")
        # The driver runs it as its own from here: the team's row, then the team's take.
        said, code = self.run_tool("row", "30", "50")
        self.assertEqual(code, 0, said)
        with open(os.path.join(registry.folder("30"), "launch.json")) as f:
            self.assertEqual(json.load(f)["rows"][0]["message"], "/autonomous-drive take 30")
        os.makedirs(registry.folder("50"))
        self.put(".claude/state/sessions/50/record.json", {"number": "50"})
        said, code = self.run_tool("take", "50", "30")
        self.assertEqual(code, 0, said)
        self.assertEqual(tool.driver("50"), "30")
        said, code = self.run_tool("drive", "30", "05")
        self.assertEqual(code, 1)
        self.assertIn("Session 05 holds no plan of teams.", said)
        self.word("30", "05")
        said, code = self.run_tool("end", "30")
        self.assertEqual(code, 0, said)
        self.assertNotIn(drive.autonomous("30").get("state"), ("running", "paused"))

    # Guards: a team launching past a pause I set before it.
    def test_a_pause_before_a_team_holds_its_launch_until_resumed(self):
        at = ".claude/state/sessions/05/autonomous-drive/50"
        self.plan(at, [[self.mission(at, "A1", "one")]])
        self.put(".claude/state/sessions/05/autonomous-drive/drive.json", {"started": "2026-11-13T20:00:00",
                                                                      "state": "running"})
        self.put(".claude/state/sessions/05/teams.json", {"teams": [
            {"seat": "40", "name": "trunk team", **CHOSEN},
            {"seat": "50", "name": "late team", "pause": True, **CHOSEN}]})
        self.put(".claude/state/sessions/40/drive.json", {"drive": "plan", "state": "ended"})
        said, code = self.run_tool("check", "05")
        self.assertIn("  Before team 50 launches.", said)
        page = os.path.join(registry.folder("05"), "launch.json")
        said, code = self.run_tool("row", "05", "50")
        self.assertEqual(code, drive.PAUSED, said)
        self.assertIn("Pause point reached: before team 50 launches. Nothing new launches.", said)
        self.assertIn("Finished: team 40.", said)
        self.assertFalse(os.path.exists(page))
        said, code = self.run_tool("row", "05", "50")
        self.assertEqual(code, 1)
        self.assertIn("The autonomous drive is paused before team 50", said)
        self.assertFalse(os.path.exists(page))
        said, code = self.run_tool("resume", "05")
        self.assertIn("Resumed. Next: `python3 .claude/tools/autonomous-drive.py row 05 50`", said)
        said, code = self.run_tool("row", "05", "50")
        self.assertEqual(code, 0, said)
        self.assertIn("Team 50's row is on session 05's launch page.", said)
        self.assertTrue(os.path.isfile(page))

    def a_written_plan(self) -> str:
        """Thinker 05's plan of team 50, two missions, nothing launched; driver 30 and lead 50 claimed. Its folder."""
        at = ".claude/state/sessions/05/autonomous-drive/50"
        self.plan(at, [[self.mission(at, "A1", "one"), self.mission(at, "A2", "two")]])
        self.put(".claude/state/sessions/05/teams.json", {"teams": [{"seat": "50", "name": "late team", **CHOSEN}]})
        for n in ("30", "50"):
            self.put(f".claude/state/sessions/{n}/record.json", {"number": n})
        return at

    def rows(self, rows: dict) -> None:
        """The revision's record, as its plan's writer keeps it: each mission's row replaced."""
        p = os.path.join(registry.folder("05"), "autonomous-drive", "revision.json")
        with open(p) as f:
            r = json.load(f)
        self.put(".claude/state/sessions/05/autonomous-drive/revision.json", {**r, "missions": rows})

    def a_driven_revision(self, rows: dict) -> dict:
        """Thinker 05's written plan, its revision opened with ROWS, then driver 30
        takes it and lead 50 takes team 50's plan, each mission queued. Team 50's plan."""
        self.a_written_plan()
        self.run_tool("revise", "05")
        self.rows(rows)
        for argv in (("drive", "30", "05"), ("take", "50", "30")):
            said, code = self.run_tool(*argv)
            self.assertEqual(code, 0, said)
        p = os.path.join(registry.folder("50"), "stages.json")
        with open(p) as f:
            plan = json.load(f)
        for m in tool.missions(plan):
            m["queued"] = "2026-12-01T17:00:00"
        self.put(".claude/state/sessions/50/stages.json", plan)
        return plan

    def launching(self, plan: dict) -> list:
        """The missions team 50's launch page would launch now, as its Launch press or a fire takes them."""
        lp = page.tool("launch-page")
        rows = [{"uid": i, "mission": m["id"], "name": m["name"], "message": "Go."}
                for i, m in enumerate(tool.missions(plan), 1)]
        with patch.object(lp.launch, "free", lambda **_: ["seat"]):
            return lp.ready("50", rows)[0]

    # Guards: the build waiting whole on a revision that spares most of the plan.
    def test_a_driver_takes_a_plan_whose_revision_is_open(self):
        at = self.a_written_plan()
        said, code = self.run_tool("revise", "05")
        self.assertEqual(code, 0, said)
        self.assertIn("A driver may take the plan.", said)
        said, code = self.run_tool("check", "05")
        self.assertEqual(code, 0, said)
        self.assertIn("Revision: open since", said)
        self.assertIn("  Held back: 2 of 2 missions.", said)
        self.assertIn("Ready: every line holds.", said)
        said, code = self.run_tool("drive", "30", "05")
        self.assertEqual(code, 0, said)
        # The record stays with its writer, 05, and names the driver now holding the plan.
        r = tool.revision("05")
        self.assertEqual((r.get("state"), r.get("drive")), ("open", "30"))
        self.assertFalse(os.path.exists(os.path.join(tool.home("30"), "revision.json")))
        self.assertFalse(os.path.exists(os.path.join(self.root.name, at)))
        said, code = self.run_tool("take", "50", "30")
        self.assertEqual(code, 0, said)
        self.assertEqual(tool.named("05"), ["50-A1", "50-A2"])
        # A seat's own plan, run where it was written, starts too.
        own = ".claude/state/sessions/06"
        self.plan(own, [[self.mission(own, "A1", "one")]])
        self.run_tool("revise", "06")
        said, code = self.run_tool("start", "06")
        self.assertEqual(code, 0, said)
        self.assertIn("The autonomous drive runs", said)
        # Driven, my giving up can no longer put the copy back over launched work.
        said, code = self.run_tool("unrevise", "05")
        self.assertEqual(code, 1)
        self.assertIn("Refused: session 05's plan is driven, by session 30.", said)

    # Guards: a mission the revision changes, or one resting on it, built before its revised words.
    def test_only_a_mission_spared_with_every_need_spared_launches(self):
        plan = self.a_driven_revision({"50-A1": {"verdict": "unchanged", "line": "It names no changed rule."},
                                       "50-A2": {"verdict": "edited", "line": "Rule 1, its first sentence."}})
        self.assertEqual(self.launching(plan), ["A1"])
        # A mission whose needs are met launches only when each mission it needs, all the way down, is spared too.
        b1 = {"id": "B1", "name": "three", "needs": [{"on": "A2", "result": "its table"}]}
        b2 = {"id": "B2", "name": "four", "needs": [{"on": "A1", "result": "its page"}]}
        c1 = {"id": "C1", "name": "five", "needs": [{"on": "B1", "result": "its route"}]}
        grown = {"stages": [plan["stages"][0], {"missions": [b1, b2]}, {"missions": [c1]}]}
        rows = {"50-A1": {"verdict": "unchanged"}, "50-A2": {"verdict": "edited"},
                "50-B1": {"verdict": "unchanged"}, "50-B2": {"verdict": "unchanged"}, "50-C1": {"verdict": "unchanged"}}
        self.rows(rows)
        self.assertEqual(sorted(revision.holds("50", grown)), ["A2", "B1", "C1"])
        self.assertIn("A2 reads edited in session 05's open revision", revision.holds("50", grown)["C1"])
        # A mission with no row yet waits too, and one already launched is past holding.
        self.rows({k: v for k, v in rows.items() if k != "50-B2"})
        self.assertIn("B2", revision.holds("50", grown))
        grown["stages"][0]["missions"][1]["session"] = "52"
        self.rows(rows)
        self.assertEqual(sorted(revision.holds("50", grown)), ["B1", "C1"])
        # A record that no longer parses holds every mission back.
        self.put(".claude/state/sessions/05/autonomous-drive/revision.json", "{")
        self.assertEqual(self.launching(plan), [])

    # Guards: my ruling during the drive lost, or the revision stuck open once its drive runs.
    def test_the_open_revision_takes_new_rulings_while_its_drive_runs(self):
        spared = {"verdict": "unchanged", "line": "It names no changed rule."}
        plan = self.a_driven_revision({"50-A1": spared, "50-A2": spared})
        self.assertEqual(self.launching(plan), ["A1", "A2"])
        # A new ruling reaches A2 mid-drive: the revision stays open, and A2 waits for its edit.
        said, code = self.run_tool("revise", "05")
        self.assertEqual(code, 0, said)
        self.assertIn("already open", said)
        edited = {"verdict": "edited", "line": "Rule 2, my new ruling."}
        self.rows({"50-A1": spared, "50-A2": edited})
        self.assertEqual(self.launching(plan), ["A1"])
        said, code = self.run_tool("revised", "05")
        self.assertEqual(code, 1)
        self.assertIn("50-A2 is edited, with no proof", said)
        self.assertEqual(self.launching(plan), ["A1"])
        self.rows({"50-A1": spared, "50-A2": {**edited, "proof": "Read again: it holds."}})
        said, code = self.run_tool("revised", "05")
        self.assertEqual(code, 0, said)
        self.assertIn("Each mission it held back launches once ready.", said)
        self.assertEqual(self.launching(plan), ["A1", "A2"])

    # Guards: a revision closed on a mission nobody read, or one edited and never proven.
    def test_revised_closes_only_on_its_three_proofs(self):
        at = self.a_written_plan()
        self.run_tool("revise", "05")
        said, code = self.run_tool("revised", "05")
        self.assertEqual(code, 1)
        self.assertIn("Every mission holds its verdict: fails.", said)
        self.assertIn("50-A1 holds no verdict", said)
        self.assertIn("50-A2 holds no verdict", said)
        self.rows({"50-A1": {"verdict": "edited", "line": "Rule 1, its first sentence."},
                   "50-A2": {"verdict": "unchanged", "line": "It names no changed rule."}})
        said, code = self.run_tool("revised", "05")
        self.assertEqual(code, 1)
        self.assertIn("Every mission holds its verdict: holds.", said)
        self.assertIn("Every changed mission is proven: fails.", said)
        self.assertIn("50-A1 is edited, with no proof", said)
        self.rows({"50-A1": {"verdict": "edited", "line": "Rule 1, its first sentence.", "proof": "Read again: it holds."},
                   "50-A2": {"verdict": "unchanged", "line": "It names no changed rule."}})
        objectives = os.path.join(self.root.name, at, "missions", "A2-objectives.md")
        os.rename(objectives, objectives + ".away")
        said, code = self.run_tool("revised", "05")
        self.assertEqual(code, 1)
        self.assertIn("The plan's check holds: fails.", said)
        self.assertIn("A2 has no objectives file", said)
        os.rename(objectives + ".away", objectives)
        said, code = self.run_tool("revised", "05")
        self.assertEqual(code, 0, said)
        self.assertIn("Session 05's revision is closed", said)
        self.assertFalse(os.path.exists(os.path.join(registry.folder("05"), "revision-copy")))
        self.assertIn("Ready: every line holds.", self.run_tool("check", "05")[0])
        said, code = self.run_tool("drive", "30", "05")
        self.assertEqual(code, 0, said)

    # Guards: a revision I give up leaving my plan half edited, or holding it for good.
    def test_unrevise_returns_the_plan_to_its_opening_copy(self):
        at = self.a_written_plan()
        mission = os.path.join(self.root.name, at, "missions", "A1-one.md")
        with open(mission) as f:
            before = f.read()
        self.run_tool("revise", "05")
        self.put(f"{at}/missions/A1-one.md", "# A1 — one\n\nEdited.\n")
        self.put(f"{at}/missions/A3-three.md", "# A3 — three\n\nNew.\n")
        self.rows({"50-A1": {"verdict": "edited", "line": "Rule 1.", "flows": ["book"], "neighbours": ["50-A2"]},
                   "50-A2": {"verdict": "unchanged", "line": "None.", "flows": ["cancel"], "neighbours": ["50-A1"]}})
        # A second revise opens nothing, and keeps the first copy.
        said, code = self.run_tool("revise", "05")
        self.assertEqual(code, 0, said)
        self.assertIn("already open", said)
        said, code = self.run_tool("unrevise", "05")
        self.assertEqual(code, 0, said)
        self.assertIn("Session 05's plan is as its revision found it.", said)
        with open(mission) as f:
            self.assertEqual(f.read(), before)
        self.assertFalse(os.path.exists(os.path.join(self.root.name, at, "missions", "A3-three.md")))
        self.assertFalse(os.path.exists(os.path.join(registry.folder("05"), "revision-copy")))
        # The read of each mission the revision never changed is kept.
        with open(os.path.join(registry.folder("05"), "autonomous-drive", "revision.json")) as f:
            kept = json.load(f)
        self.assertEqual(kept["missions"], {"50-A2": {"flows": ["cancel"], "neighbours": ["50-A1"]}})
        self.assertIn("Ready: every line holds.", self.run_tool("check", "05")[0])
        said, code = self.run_tool("unrevise", "05")
        self.assertEqual(code, 1)
        self.assertIn("Session 05 holds no open revision.", said)
        said, code = self.run_tool("drive", "30", "05")
        self.assertEqual(code, 0, said)

    # Guards: a revision opened on a plan already running, its launched missions edited under their sessions.
    def test_revise_refuses_a_plan_whose_drive_runs(self):
        at = self.a_written_plan()
        self.put(".claude/state/sessions/05/autonomous-drive/drive.json", {"started": "2026-11-13T20:00:00",
                                                                      "state": "running"})
        said, code = self.run_tool("revise", "05")
        self.assertEqual(code, 1)
        self.assertIn("Session 05's drive already runs: a revision is of a plan before its drive.", said)
        os.remove(os.path.join(registry.folder("05"), "autonomous-drive", "drive.json"))
        self.plan(at, [[{**self.mission(at, "A1", "one"), "session": "51"}]])
        self.assertIn("drive already runs", self.run_tool("revise", "05")[0])
        os.makedirs(registry.folder("06"))
        said, code = self.run_tool("revise", "06")
        self.assertEqual(code, 1)
        self.assertIn("Session 06 holds no plan to revise.", said)


if __name__ == "__main__":
    unittest.main()
