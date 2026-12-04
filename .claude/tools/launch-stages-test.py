#!/usr/bin/env python3
"""Check what a team's launch page never loses or sweeps, on a made-up
sessions folder of its own, never a real seat, pane or account.

Team 70's plan holds stages A, B and C, each later mission naming the one
it needs: B1 needs A1, C1 needs B1. A launch never takes a seat holding a
stopped session's work, and neither my save nor a changed plan drops a
row or what I set on it. Every boot line is caught, never typed."""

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


def tool(name: str, as_: str):
    spec = importlib.util.spec_from_file_location(as_, os.path.join(HERE, name))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


page = tool("launch-page.py", "launch_page_stages_test")
schedule = tool("schedule.py", "schedule_stages_test")

TREE = [{"window": "w", "tabs": [{"tab": "t", "root": {"pane": "lead"}}]}]
MISSIONS = [[("A1", "help pages", "claude-opus-5-5", "high", None),
             ("A2", "search routes", "claude-opus-5-5", "medium", None)],
            [("B1", "walk check", "claude-opus-5-5", "medium", "A1")],
            [("C1", "close out", "claude-fable-5-2", "high", "B1")]]


class StagesTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        work = os.path.join(self.root.name, ".claude", "state", "sessions")
        self.team = os.path.join(work, "70")
        os.makedirs(os.path.join(self.team, "missions"))
        os.makedirs(os.path.join(self.team, "answers"))
        self.order = ["2", "3"]
        self.turn = [0]
        self.typed = []

        def take():
            a = self.order[self.turn[0] % len(self.order)]
            self.turn[0] += 1
            return a

        def follow(nn, row, pane, by, made):
            # Its session claims its number: the row leaves the page.
            launch.mark(nn, row["uid"], None)

        config = {a: f"CLAUDE_CONFIG_DIR=/acct{a} " for a in ("1", "2", "3", "4")}
        for p in (patch.object(registry, "ROOT", self.root.name), patch.object(registry, "WORK", work),
                  patch.object(registry, "entries", lambda: {"70": {"number": "70"}}),
                  patch.object(registry, "claude_records", lambda fresh=False: {}),
                  patch.object(launch.iterm, "tree", lambda: TREE), patch.object(launch.iterm, "name"),
                  patch.object(page.panes, "pane", lambda *a: ""),
                  patch.object(launch, "place", lambda r, made, windows: f"pane-{r['uid']}"),
                  patch.object(launch, "follow", follow),
                  patch.object(panes, "settle"), patch.dict(panes.CONFIG, config, clear=True),
                  patch.object(panes, "say", lambda pane, line: self.typed.append(line) or True),
                  patch.object(accounts, "take", take), patch.object(accounts, "pinned", lambda a: ""),
                  patch.object(accounts, "read", lambda: {"order": list(self.order), "next": 0}),
                  patch.object(launch, "default", lambda: {"model": "claude-opus-5-5", "effort": "max"}),
                  patch.object(launch, "why_not", lambda a: "")):
            p.start()
            self.addCleanup(p.stop)
        stages = []
        for i, ms in enumerate(MISSIONS):
            out = []
            for mid, name, model, effort, on in ms:
                file = f".claude/state/sessions/70/missions/{mid}-{name.replace(' ', '-')}.md"
                out.append({"id": mid, "name": name, "file": file, "model": model, "effort": effort,
                            **({"needs": [{"on": on, "result": f"{on}'s work"}]} if on else {})})
            stages.append({"name": f"Stage {chr(65 + i)}", "missions": out})
        self.write("stages.json", {"stages": stages, "finish": []})

    def write(self, name: str, d: dict) -> None:
        with open(os.path.join(self.team, name), "w") as f:
            json.dump(d, f)

    def read(self, name: str) -> dict:
        with open(os.path.join(self.team, name)) as f:
            return json.load(f)

    def page_file(self) -> dict:
        return self.read("launch.json")

    def rows(self) -> dict:
        return {r["mission"]: r for r in self.page_file()["rows"]}

    def press(self, rows: list) -> str:
        """My save on the page, as its script sends it."""
        return page.take_for("70", [""])({"act": ["save"], "rows": [json.dumps(rows)],
                                          "seen": [json.dumps([r["uid"] for r in rows])]})

    def booted(self, n: str) -> str:
        line = next(line for line in self.typed if f"/0-session-start {n} " in line)
        return line

    def queue(self, *ids) -> None:
        """The team lead queues the ready missions, as plan-page.py queue stamps them."""
        plans.change("70", lambda p: [m.update(queued="2026-11-23T20:00:00") for s in p["stages"]
                                      for m in s["missions"] if m["id"] in ids])

    # Guards: a launch taking a seat that holds a stopped session's work, which its claim would sweep
    def test_a_seat_holding_a_stopped_sessions_work_is_never_taken(self):
        schedule.plan("70")
        self.queue("A1", "A2")
        os.makedirs(registry.folder("72"))
        with open(os.path.join(registry.folder("72"), "report.md"), "w") as f:
            f.write("left\n")
        schedule.fire("70", page)
        self.assertIn("A2 search routes", self.booted("73"))
        self.assertFalse(any("/0-session-start 72 " in line for line in self.typed))

    # Guards: a save from the page dropping the rows it never showed
    def test_a_save_keeps_the_rows_the_page_never_showed(self):
        schedule.plan("70")
        rows = self.page_file()["rows"]
        launch.numbered(rows)
        shown, _ = page.folded("70", rows)
        self.assertEqual([r["mission"] for r in shown], ["A1", "A2"])
        self.assertEqual(self.press(shown), "")
        self.assertEqual(sorted(self.rows()), ["A1", "A2", "B1", "C1"])

    # Guards: planning again overwriting what I set on a row, or leaving it pointed at the wrong mission file
    def test_a_plan_changed_keeps_my_rows_and_follows_a_renumbered_mission(self):
        schedule.plan("70")
        mine = [dict(r) for r in self.page_file()["rows"]]
        next(r for r in mine if r["mission"] == "A2").update(effort="low")
        self.press(mine)
        stages = self.read("stages.json")
        # A1 leaves the plan, and A2 is renumbered A1. B1 needed A1: it now needs the new A1.
        a2 = stages["stages"][0]["missions"].pop()
        stages["stages"][0]["missions"] = [{**a2, "id": "A1", "file": a2["file"].replace("/A2-", "/A1-")}]
        self.write("stages.json", stages)
        schedule.plan("70")
        rows = self.rows()
        self.assertEqual(sorted(rows), ["A1", "B1", "C1"])
        self.assertEqual((rows["A1"]["name"], rows["A1"]["effort"]), ("search routes", "low"))
        self.assertIn("/A1-search-routes.md", rows["A1"]["message"])


if __name__ == "__main__":
    unittest.main()
