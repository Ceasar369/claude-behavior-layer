#!/usr/bin/env python3
"""Check a fire takes each mission it launches into its lead's drive, on a made-up sessions folder."""
# Never a real seat, pane or account: every boot line is caught, never typed.

import contextlib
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
import heavy  # noqa: E402
import launch  # noqa: E402
import needs  # noqa: E402
import panes  # noqa: E402
import plans  # noqa: E402
import registry  # noqa: E402
import successor  # noqa: E402
import ties  # noqa: E402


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
                  patch.object(heavy, "LOG", self.line(0)),
                  patch.object(launch.iterm, "tree", lambda: TREE), patch.object(launch.iterm, "name"),
                  patch.object(launch.iterm, "close"),
                  patch.object(page.panes, "pane", lambda *a: ""),
                  patch.object(launch, "place", lambda r, made, windows: f"pane-{r['uid']}"),
                  patch.object(launch, "follow", follow),
                  patch.object(panes, "settle"), patch.dict(panes.CONFIG, config, clear=True),
                  patch.object(panes, "say", lambda pane, line: self.typed.append(line) or True),
                  patch.object(accounts, "take", lambda: "2"), patch.object(accounts, "bans", lambda: {}),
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

    def line(self, n: int) -> str:
        """The test line's log, N made-up runs waiting in it, one more started, and one gone silent."""
        path, now = os.path.join(self.root.name, "log"), time.time()
        at = lambda ago: time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now - ago))
        with open(path, "w") as f:
            f.write(f"{at(600)} · waits for the run ahead of it · session 40, in code/gone\n"
                    f"{at(30)} · waits for the run ahead of it · session 41, in code/a\n"
                    f"{at(20)} · starts · session 41, in code/a · memory free 60%\n")
            f.writelines(f"{at(10)} · waits for the {i + 1} runs ahead of it · session {i + 51}, in code/a\n" for i in range(n))
        return path

    def fire(self) -> list:
        lines, _ = schedule.fire(LEAD, page)
        return lines

    def sessions(self) -> dict:
        """Each session the fire booted, by its mission: {"A1": "71"}."""
        return {k: n for n, (lead, k) in plans.owners(self.held).items() if lead == LEAD}

    # Guards: a fire leaving the missions it launched unwatched, stall S29; a fire taking a
    # session another seat already drives; a fire taking a number its failed launch never claimed.
    def test_a_fire_takes_each_mission_it_launches_and_no_other(self):
        lines = self.fire()
        booted = self.sessions()
        self.assertEqual(sorted(booted), ["A1", "A2"], lines)
        self.assertEqual(sorted(successor.taken(LEAD)), sorted(booted.values()), lines)
        self.assertEqual(successor.driven(booted["A1"], self.held), LEAD)

        self.doCleanups()
        self.setUp()
        self.driven_by_other.add("A1")
        lines = self.fire()
        booted = self.sessions()
        self.assertNotIn(booted["A1"], successor.taken(LEAD), lines)
        self.assertIn(booted["A2"], successor.taken(LEAD), lines)
        self.assertTrue(any(f"session {booted['A1']}" in line and f"seat {OTHER}" in line for line in lines),
                        lines)

        self.doCleanups()
        self.setUp()
        self.fails.add("A1")
        lines = self.fire()
        booted = self.sessions()
        self.assertNotIn("A1", booted, lines)
        self.assertEqual(sorted(successor.taken(LEAD)), [booted["A2"]], lines)

    # Guards: my lead driving, answering or timing a session I think with myself.
    def test_a_fire_launches_a_thinking_mission_and_leaves_it_to_me(self):
        folder = os.path.join(self.root.name, needs.PROTOCOLS)
        os.makedirs(folder)
        open(os.path.join(folder, f"{plans.THINKING}.md"), "w").close()
        plans.change(LEAD, lambda p: p["stages"][0]["missions"][0].update(protocol=plans.THINKING))
        os.remove(os.path.join(self.team, launch.FILE))
        schedule.plan(LEAD)
        row = next(r for r in page.load(LEAD) if r["mission"] == "A1")
        self.assertTrue(ties.for_me(row["message"]), row)
        self.assertFalse(launch.builds(row), row)
        with patch.object(drive, "read", lambda nn: {"drive": "plan", "state": "running", "passed": [], "closed": []}
                          if nn == LEAD else {}):
            lines = self.fire()
            booted = self.sessions()
            self.assertEqual(sorted(lines), ["A1 launched", "A2 launched"])
            self.assertEqual(sorted(successor.taken(LEAD)), [booted["A2"]])
            self.assertEqual(successor.driven_all(self.held), {booted["A2"]: LEAD})

    # Guards: 22 December, sessions waiting 47 hours in all on a test line new builders kept filling.
    def test_a_fire_waits_while_five_runs_wait_then_goes_at_four_and_my_words_go_at_once(self):
        self.line(5)
        seen = []

        def shortens(seconds):
            seen.append(sorted(self.sessions()))
            if len(seen) == 3:
                self.line(4)
        said = io.StringIO()
        with patch.object(heavy.time, "sleep", shortens), contextlib.redirect_stderr(said):
            self.fire()
        self.assertEqual(seen, [[], [], []])
        self.assertEqual(sorted(self.sessions()), ["A1", "A2"])
        self.assertEqual(said.getvalue().splitlines(), [
            "The launch waits: 5 test runs wait in this Mac's line. It goes by itself once 4 or fewer do. "
            "Leave this command running."])

        self.doCleanups()
        self.setUp()
        self.line(5)
        talk = os.path.join(self.root.name, "70.jsonl")
        with open(talk, "w") as f:
            f.write(json.dumps({"type": "user", "timestamp": "2026-12-01T10:00:00.000Z",
                                "message": {"content": "Launch two builders for the themes page."}}) + "\n")
        self.held[LEAD]["transcript"] = talk
        with patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "sid-70"}), \
                patch.object(heavy.time, "sleep", side_effect=AssertionError("it waited")):
            self.fire()
        self.assertEqual(sorted(self.sessions()), ["A1", "A2"])

    # Guards: my press during a fire's wait refused, failed by the fire's end, or left outside the lead's drive.
    def test_my_press_during_a_wait_launches_and_a_fire_cut_short_leaves_it_alone(self):
        self.line(5)

        def presses(seconds):
            rows = page.load(LEAD)
            said = page.take_for(LEAD, [""], launch.run)({"act": ["launch"], "rows": [json.dumps(rows)],
                                                         "seen": [json.dumps([r["uid"] for r in rows])]})
            self.assertEqual(said, "")
            self.line(4)
        with patch.object(schedule.time, "sleep", presses), contextlib.redirect_stderr(io.StringIO()):
            lines, every = schedule.fire(LEAD, page)
        self.assertEqual((lines, every), (["A1 launched by your press", "A2 launched by your press"], True))
        self.assertEqual(sorted(successor.taken(LEAD)), sorted(self.sessions().values()))

        for scheduled, booting in ((True, False), (False, False), (True, True)):
            self.doCleanups()
            self.setUp()
            fd = launch.claim(LEAD) if booting else -1
            if booting:
                rows = page.load(LEAD)
                page.save(LEAD, [{**r, "status": "booting"} for r in rows])
            with patch.dict(schedule.WAITS, {LEAD: scheduled}):
                schedule.cut_short(page, LEAD)
            self.assertEqual(schedule.NEEDS == page.whole(LEAD).get(page.AFTER), scheduled and not booting)
            self.assertEqual({r.get("status") for r in page.load(LEAD)}, {"booting"} if booting else {None})
            if booting:
                os.close(fd)


if __name__ == "__main__":
    unittest.main()
