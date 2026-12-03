#!/usr/bin/env python3
"""Check the Driver tab draws a team lead's own plan while it drives its sessions.

  teams-page-test.py [OwnPlan]
"""

import importlib.util
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
spec = importlib.util.spec_from_file_location("teams_page_test", os.path.join(HERE, "teams-page.py"))
teams_page = importlib.util.module_from_spec(spec)
spec.loader.exec_module(teams_page)
import successor  # noqa: E402
import trial  # noqa: E402


class OwnPlan(unittest.TestCase):
    """Team lead 10 drives 11, its plan's A1, as session 20 drove 21's B1."""

    def setUp(self):
        world = trial.world()
        self.w = world.__enter__()
        self.addCleanup(world.__exit__, None, None, None)
        mission = self.w.put("10", "missions/A1-trial-work.md", "# A1 — trial work\n\nIt works.\n")
        self.w.put("10", "missions/A1-objectives.md", "# A1 · objectives\n\n- [ ] It holds.\n")
        with open(os.path.join(self.w.work, "10", "stages.json")) as f:
            plan = json.load(f)
        plan["stages"][0]["missions"][0]["file"] = mission
        self.w.put("10", "stages.json", json.dumps(plan, indent=1) + "\n")
        self.w.put("10", successor.FILE, json.dumps({"11": {"topic": "", "taken": "2026-11-01T09:05:00",
                                                            "title": "11-trial-work", "bookmark": "",
                                                            "session": self.w.held["11"]["session_id"]}}) + "\n")

    def test_its_plan_is_one_team_with_every_mission(self):
        d = teams_page.world("10")
        self.assertEqual([t["seat"] for t in d["teams"]], ["10"])
        team = d["teams"][0]
        self.assertEqual([m["id"] for s in team["stages"] for m in s["missions"]], ["A1", "A2", "A3"])
        a1 = team["stages"][0]["missions"][0]
        self.assertEqual(a1["state"], "running")
        self.assertEqual([line for _, line, _ in a1["lines"]], ["It holds."])

    def test_its_tab_opens_each_mission_with_its_objectives(self):
        html = teams_page.draw(teams_page.world("10"))
        self.assertIn('data-k="10-A1"', html)
        self.assertIn("It holds.", html)
        self.assertIn('data-k="10-A2"', html)

    def test_one_team_flips_its_stages(self):
        html = teams_page.draw(teams_page.world("10"))
        self.assertIn('class="tchart lr one" style="--teams:1;--stages:1"', html)
        self.assertIn(".tchart.tb.one .trow", html)

    # Guards: one plan on two pages, "03 and 30 both show the Driver tab"
    def test_a_lead_driving_only_its_own_missions_wears_no_driver_tab(self):
        self.assertIsNone(teams_page.tab("10"))
        # A session it drives outside its plan still needs the tab: nothing else shows it.
        held = json.loads(open(os.path.join(self.w.work, "10", successor.FILE)).read())
        held["05"] = {"topic": "", "taken": "2026-11-01T09:06:00", "title": self.w.held["05"]["title"],
                      "bookmark": "", "session": self.w.held["05"]["session_id"]}
        self.w.put("10", successor.FILE, json.dumps(held) + "\n")
        self.assertEqual(teams_page.tab("10")[0], "1 session")

    # Guards: a mission's number read as its session's on a tile
    def test_a_plan_holding_numbers_draws_each_mission_by_its_number(self):
        plain = teams_page.draw(teams_page.world("10"))
        self.assertIn('<span class="chip" style="--c:var(--green)">11-A1</span>', plain)
        for mark in ('class="sqr"', "mission 0", "plan-numbers", "<details"):
            self.assertNotIn(mark, plain, mark)
        with open(os.path.join(self.w.work, "10", "stages.json")) as f:
            plan = json.load(f)
        for no, m in enumerate(plan["stages"][0]["missions"], 1):
            m["no"] = no
        # Session 41 holds no folder there, so the mission it ran has stopped.
        plan["stages"][0]["missions"][2].update(session="41", title="41-gone-work")
        self.w.put("10", "stages.json", json.dumps(plan, indent=1) + "\n")
        html = teams_page.draw(teams_page.world("10"))
        self.assertIn('<span class="sqr" style="--c:var(--green)" title="session 11, mission 01">01'
                      '<span class="m">11</span></span>', html)
        self.assertIn('<span class="chip" style="--c:var(--grey)">mission 02</span>', html)
        self.assertIn('<span class="sname"><b>Stage A</b> · needs nothing</span>', html)
        self.assertIn("✓ 1 finished</span></summary>", html)
        self.assertIn(".sqr .m", html)
        self.assertNotIn(">11-A1<", html)


if __name__ == "__main__":
    unittest.main()
