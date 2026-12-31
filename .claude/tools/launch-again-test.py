#!/usr/bin/env python3
"""Reason: a ruled flow. Checks a mission whose session went away unchecked launches again, on a made-up sessions folder."""

import importlib.util
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import accounts  # noqa: E402
import heavy  # noqa: E402
import launch  # noqa: E402
import needs  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402

# No launch here waits on this Mac's real test line.
heavy.queued = lambda: 0


def tool(name: str, as_: str):
    spec = importlib.util.spec_from_file_location(as_, os.path.join(HERE, name))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


page = tool("launch-page.py", "launch_page_again_test")
schedule = tool("schedule.py", "schedule_again_test")
needs_tool = tool("needs.py", "needs_again_test")

TREE = [{"window": "w", "tabs": [{"tab": "t", "root": {"pane": "lead"}}]}]
MISSIONS = [[("A1", "first tiny", None), ("A2", "plain mission", None)],
            [("B1", "second tiny", "A1")]]


class AgainTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        work = os.path.join(self.root.name, ".claude", "state", "sessions")
        self.team = os.path.join(work, "70")
        os.makedirs(os.path.join(self.team, "missions"))
        os.makedirs(os.path.join(self.team, "answers"))
        self.held = {"70": {"number": "70"}}
        self.typed = []
        self.turn = [0]

        def take():
            a = ["2", "3"][self.turn[0] % 2]
            self.turn[0] += 1
            return a

        def follow(nn, row, pane, by, made):
            launch.mark(nn, row["uid"], None)

        config = {n: f"CLAUDE_CONFIG_DIR=/account-{label} "
                  for n, label in (("1", "default"), ("2", "a"), ("3", "b"), ("4", "spare"))}
        for p in (patch.object(registry, "ROOT", self.root.name), patch.object(registry, "WORK", work),
                  patch.object(registry, "entries", lambda: dict(self.held)),
                  patch.object(registry, "claude_records", lambda fresh=False: {}),
                  patch.object(launch.iterm, "tree", lambda: TREE), patch.object(launch.iterm, "name"),
                  patch.object(page.panes, "pane", lambda *a: ""),
                  patch.object(launch, "place", lambda r, made, windows: f"pane-{r['uid']}"),
                  patch.object(launch, "follow", follow),
                  patch.object(panes, "settle"), patch.dict(panes.CONFIG, config, clear=True),
                  patch.object(panes, "say", lambda pane, line: self.typed.append(line) or True),
                  patch.object(accounts, "take", take), patch.object(accounts, "bans", lambda: {}),
                  # The order alone gives accounts here, never this Mac's own account rule.
                  patch.object(accounts, "rule", lambda: {}),
                  patch.object(accounts, "read", lambda: {"order": ["2", "3"], "next": 0}),
                  patch.object(launch, "default", lambda: {"model": "claude-opus-5-5", "effort": "high"}),
                  patch.object(launch, "why_not", lambda a: "")):
            p.start()
            self.addCleanup(p.stop)
        stages = []
        for i, ms in enumerate(MISSIONS):
            out = []
            for mid, name, on in ms:
                file = f".claude/state/sessions/70/missions/{mid}-{name.replace(' ', '-')}.md"
                out.append({"id": mid, "name": name, "file": file,
                            **({"needs": [{"on": on, "result": f"{on}'s work"}]} if on else {})})
            stages.append({"name": f"Stage {chr(65 + i)}", "missions": out})
        with open(os.path.join(self.team, "stages.json"), "w") as f:
            json.dump({"stages": stages, "finish": []}, f)

    def queue(self, *ids) -> None:
        """The team lead queues missions, as plan-page.py queue stamps them."""
        plans.change("70", lambda p: [m.update(queued="2026-11-30T18:00:00") for s in p["stages"]
                                      for m in s["missions"] if m["id"] in ids])

    def fire(self) -> list:
        """The page fires: each boot line typed this time."""
        before = len(self.typed)
        schedule.fire("70", page)
        return self.typed[before:]

    def claims(self, line: str, k: str) -> str:
        """The session a boot line started claims its number, as the claim hook writes it."""
        n = line.split("/0-session ")[1][:2]
        title = f"{n}-{k.lower()}-" + plans.mission("70", k)["name"].replace(" ", "-")
        self.held[n] = {"number": n, "title": title, "claimed": "2026-11-30T18:01:00"}
        plans.change("70", lambda p: [m.update(session=n, title=title) for s in p["stages"]
                                      for m in s["missions"] if m["id"] == k])
        return n

    def gone(self, n: str) -> None:
        """Session N goes away, as /9-stop ends it: its record and folder go."""
        del self.held[n]
        shutil.rmtree(registry.folder(n), ignore_errors=True)

    def waits(self, k: str) -> list:
        p = plans.plan("70")
        stopped, checked = needs_tool.seen("70", p)
        return needs.waits(p, k, stopped, checked, [])

    def again(self, k: str, account: str) -> int:
        with patch("sys.stdout"):
            return needs_tool.main(["again", "70", k, account])

    def test_a_mission_gone_unchecked_launches_again_and_its_need_waits_for_its_check(self):
        # A mission never launched, still running, or checked is refused.
        schedule.plan("70")
        self.assertEqual(self.again("A1", "3"), 1)
        self.queue("A1")
        n = self.claims(self.fire()[0], "A1")
        self.assertEqual(self.again("A1", "3"), 1)
        self.gone(n)
        with open(os.path.join(self.team, "answers", "A1.md"), "w") as f:
            f.write("# Holds\n")
        self.assertEqual(self.again("A1", "3"), 1)
        self.assertEqual(plans.mission("70", "A1")["session"], n)

        # A fresh folder for the walk.
        self.doCleanups()
        self.setUp()
        schedule.plan("70")
        self.queue("A1", "A2", "B1")
        first = self.fire()
        a1 = next(line for line in first if "a1-first-tiny" in line.lower() or "A1 first tiny" in line)
        a2 = next(line for line in first if "A2 plain mission" in line)
        n1, n2 = self.claims(a1, "A1"), self.claims(a2, "A2")

        # 4. The plain mission's first launch: its own seat, the order's account, no account named.
        self.assertEqual(n2, "72")
        self.assertIn("CLAUDE_CONFIG_DIR=/account-b ", a2)
        self.assertFalse(any("second tiny" in line for line in first))
        plain = f"Plain A2: first launch as before, seat {n2}, account 3 from the order, no again."

        # A1's session goes away before its check: its seat is empty.
        self.assertEqual(n1, "71")
        self.assertIn("CLAUDE_CONFIG_DIR=/account-a ", a1)
        self.gone(n1)
        self.assertEqual(self.waits("B1"), ["A1 stopped, unchecked"])
        self.assertEqual(self.waits("A1"), [f"it already has session {n1}"])

        # 1. Its lead launches it again on account 3, from its plan's row.
        self.assertEqual(self.again("A1", "3"), 0)
        rows = {r["mission"]: r for r in launch.read("70")}
        self.assertEqual(rows["A1"]["account"], "3")
        self.queue("A1")
        second = self.fire()
        self.assertEqual(len(second), 1)
        self.assertIn(f"/0-session {n1} ", second[0])
        self.assertIn("CLAUDE_CONFIG_DIR=/account-b ", second[0])
        self.assertEqual(plans.mission("70", "A1")["id"], "A1")
        launched = f"A1 again: launched in seat {n1}, its number kept, on account 3, not 2."

        # 2. B1 waits while A1 runs again, and once it stops, until it is checked.
        self.claims(second[0], "A1")
        running = self.waits("B1")
        self.assertEqual(running, ["A1 still runs"])
        self.gone(n1)
        unchecked = self.waits("B1")
        self.assertEqual(unchecked, ["A1 stopped, unchecked"])
        self.assertEqual(self.fire(), [])
        waited = f"B1 before A1's check: not launched, waits: {running[0]}, then {unchecked[0]}."

        # 3. A1 checked: B1 launches.
        with open(os.path.join(self.team, "answers", "A1.md"), "w") as f:
            f.write("# Holds\n")
        self.assertEqual(self.waits("B1"), [])
        third = self.fire()
        self.assertEqual(len(third), 1)
        self.assertIn("B1 second tiny", third[0])
        checked = f"B1 after A1's check: launched in seat {third[0].split('/0-session ')[1][:2]}."

        # tool-tests.py shows a green test's output nowhere, so the trial's
        # four results go to the file TRIAL names, when it names one.
        if os.environ.get("TRIAL"):
            with open(os.environ["TRIAL"], "w") as f:
                f.write("".join(f"{i}. {line}\n" for i, line in enumerate((launched, waited, checked, plain), 1)))


if __name__ == "__main__":
    unittest.main()
