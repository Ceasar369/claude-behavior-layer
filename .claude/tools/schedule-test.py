#!/usr/bin/env python3
"""Check that a fire takes each mission it launches into its lead's drive,
on a made-up sessions folder of its own, never a real seat, pane or account.

Team 70's plan holds A1 and A2, both ready. Each session a fire boots
claims its number as its pane opens. Every boot line is caught, never typed."""

import importlib.util
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import accounts  # noqa: E402
import launch  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402


def tool(name: str, as_: str):
    spec = importlib.util.spec_from_file_location(as_, os.path.join(HERE, name))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


page = tool("launch-page.py", "launch_page_schedule_test")
schedule = tool("schedule.py", "schedule_test")

LEAD, OTHER = "70", "09"
TREE = [{"window": "w", "tabs": [{"tab": "t", "root": {"pane": "lead"}}]}]
MISSIONS = [("A1", "help pages"), ("A2", "search routes")]


class FireTakesTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        work = os.path.join(self.root.name, ".claude", "state", "sessions")
        self.team = os.path.join(work, LEAD)
        os.makedirs(os.path.join(self.team, "missions"))
        self.held = {LEAD: {"number": LEAD, "title": f"{LEAD}-team-lead", "session_id": "sid-70"}}
        self.typed, self.fails, self.driven_by_other = [], set(), set()

        def follow(nn, row, pane, by, made):
            """The booted session claims its number, or its launch fails."""
            if row.get("mission") in self.fails:
                launch.mark(nn, row["uid"], "failed: it never claimed its number")
                return
            n, k = row["n"], row["mission"]
            name = dict(MISSIONS)[k]
            self.held[n] = {"number": n, "title": f"{n}-{registry.kebab(f'{k} {name}')}",
                            "session_id": f"sid-{n}", "claimed": "2026-11-30T19:31:00"}
            if k in self.driven_by_other:
                self.held[OTHER] = {"number": OTHER, "title": f"{OTHER}-driver", "session_id": "sid-09"}
                successor.take(OTHER, [n])
            launch.mark(nn, row["uid"], None)

        config = {a: f"CLAUDE_CONFIG_DIR=/acct{a} " for a in ("1", "2", "3", "4")}
        for p in (patch.object(registry, "ROOT", self.root.name), patch.object(registry, "WORK", work),
                  patch.object(registry, "entries", lambda: dict(self.held)),
                  patch.object(registry, "claude_records", lambda fresh=False: {}),
                  patch.object(launch.iterm, "tree", lambda: TREE), patch.object(launch.iterm, "name"),
                  patch.object(launch.iterm, "close"),
                  patch.object(page.panes, "pane", lambda *a: ""),
                  patch.object(launch, "place", lambda r, made, windows: f"pane-{r['uid']}"),
                  patch.object(launch, "follow", follow),
                  patch.object(panes, "settle"), patch.dict(panes.CONFIG, config, clear=True),
                  patch.object(panes, "say", lambda pane, line: self.typed.append(line) or True),
                  patch.object(accounts, "take", lambda: "2"), patch.object(accounts, "pinned", lambda a: ""),
                  patch.object(accounts, "read", lambda: {"order": ["2"], "next": 0}),
                  patch.object(launch, "default", lambda: {"model": "claude-opus-5-5", "effort": "high"}),
                  patch.object(launch, "why_not", lambda a: "")):
            p.start()
            self.addCleanup(p.stop)
        missions = [{"id": k, "name": name, "file": f".claude/state/sessions/70/missions/{k}.md",
                     "queued": "2026-11-30T19:30:00"} for k, name in MISSIONS]
        with open(os.path.join(self.team, "stages.json"), "w") as f:
            json.dump({"stages": [{"name": "Stage A", "missions": missions}], "finish": []}, f)
        schedule.plan(LEAD)

    def fire(self) -> list:
        lines, _ = schedule.fire(LEAD, page)
        return lines

    def sessions(self) -> dict:
        """Each session the fire booted, by its mission: {"A1": "71"}."""
        return {k: n for n, (lead, k) in plans.owners(self.held).items() if lead == LEAD}

    # Guards: a fire leaving the missions it launched unwatched, stall S29
    def test_a_fire_takes_each_mission_it_launches(self):
        lines = self.fire()
        booted = self.sessions()
        self.assertEqual(sorted(booted), ["A1", "A2"], lines)
        self.assertEqual(sorted(successor.taken(LEAD)), sorted(booted.values()), lines)
        self.assertEqual(successor.driven(booted["A1"], self.held), LEAD)

    # Guards: a fire taking a session another seat already drives
    def test_a_session_another_seat_drives_is_refused_and_said(self):
        self.driven_by_other.add("A1")
        lines = self.fire()
        booted = self.sessions()
        self.assertNotIn(booted["A1"], successor.taken(LEAD), lines)
        self.assertIn(booted["A2"], successor.taken(LEAD), lines)
        self.assertTrue(any(f"session {booted['A1']}" in line and f"seat {OTHER}" in line for line in lines),
                        lines)

    # Guards: a fire taking a number its failed launch never claimed
    def test_a_launch_that_fails_takes_nothing(self):
        self.fails.add("A1")
        lines = self.fire()
        booted = self.sessions()
        self.assertNotIn("A1", booted, lines)
        self.assertEqual(sorted(successor.taken(LEAD)), [booted["A2"]], lines)

    # Guards: the plan's last line naming a stage by a letter, once a mission changed stage and kept its id
    def test_the_last_line_names_the_plans_own_stages(self):
        """A3 sits in stage B, its id kept."""
        plans.change(LEAD, lambda p: p["stages"].append({"name": "Stage B", "missions": [
            {"id": "A3", "name": "close out", "file": ".claude/state/sessions/70/missions/A3.md",
             "needs": [{"on": "A1", "result": "its pages"}]}]}) or True)
        self.assertTrue(schedule.plan(LEAD).endswith("stages A, B."))


if __name__ == "__main__":
    unittest.main()
