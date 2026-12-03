#!/usr/bin/env python3
"""Check what the needs engine, lib/needs.py and tools/needs.py, keeps from
launching, and what it never rewrites wrong in a plan.

The commands run on lib/trial.py's made-up sessions folder, team lead 20's
plan stood in it: a mission's session gone from the folder has stopped,
and session 11 runs. No test reads a real session's folder.

  needs-test.py
"""

import contextlib
import importlib.util
import io
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(os.path.dirname(HERE), "lib")
sys.path.insert(0, LIB)
import plans  # noqa: E402
import trial  # noqa: E402

NN = "20"
DONE = "Nothing was written."


def engine():
    """lib/needs.py, imported on first use, so a test fails on its own when it is missing."""
    import needs
    return needs


def tool():
    """tools/needs.py, loaded whole, once."""
    if "needs_tool" not in sys.modules:
        spec = importlib.util.spec_from_file_location("needs_tool", os.path.join(HERE, "needs.py"))
        found = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(found)
        sys.modules["needs_tool"] = found
    return sys.modules["needs_tool"]


def run(*argv) -> tuple:
    """One command of tools/needs.py, in this process: its exit code, and every line it printed."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            code = tool().main(list(argv))
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else 1
            if not isinstance(e.code, int) and e.code:
                print(e.code)
    return code or 0, out.getvalue()


def mission(k: str, *needs, **more) -> dict:
    m = {"id": k, "name": f"work {k.lower()}", "file": f".claude/state/sessions/20/missions/{k}-work.md", **more}
    if needs:
        m["needs"] = list(needs)
    return m


def plan(*stages, **more) -> dict:
    """Stages from lists of missions, lettered A, B, C. A stage given as
    ("pause", [...]) carries a pause point."""
    out = []
    for i, s in enumerate(stages):
        pause, ms = (True, s[1]) if isinstance(s, tuple) else (False, s)
        out.append({"name": f"Stage {chr(65 + i)}", "missions": ms, **({"pause": True} if pause else {})})
    return {**more, "stages": out}


# A mission's session, as the made-up folder stands it. Session 41 has no
# folder there, so a mission it ran has stopped. Session 11 runs.
GONE = {"session": "41", "title": "41-gone", "queued": "2026-11-01T08:00:00"}
RUNS = {"session": "11", "title": "11-trial-work", "queued": "2026-11-01T08:59:00"}


def ran(m: dict, how: dict) -> dict:
    m.update(how)
    return m


def missions_of(p: dict) -> dict:
    return {m["id"]: m for s in p["stages"] for m in s["missions"]}


class World(unittest.TestCase):
    """Each test stands in lib/trial.py's made-up folder, plan 20 in it."""

    def setUp(self):
        self.stack = contextlib.ExitStack()
        self.w = self.stack.enter_context(trial.world())
        self.addCleanup(self.stack.close)

    def stand(self, p: dict, holds=()) -> None:
        """Plan P as team lead 20's, and its lead's answer holding for each id of HOLDS."""
        self.w.put(NN, plans.PLAN, json.dumps(p, indent=1) + "\n")
        for k in holds:
            self.w.put(NN, f"answers/{k}.md", "# Holds: I stop it · read to 2026-11-01T09:00:00\n")

    def disk(self) -> dict:
        return plans.plan(NN)


class AnOrderOfMineNamingNoNeed(World):
    def held(self) -> dict:
        return plan([ran(mission("A1"), GONE), ran(mission("A2"), GONE)],
                    [mission("B1", {"on": "A1", "result": "r"}), mission("B2", {"on": "A2", "word": "after A2"}),
                     mission("B3", {"on": "A1", "result": "r"})],
                    [mission("C1", {"on": "B3", "result": "r"})])

    # Guards: a mission held by my word launching before I lift the hold
    def test_a_hold_keeps_its_mission_until_lifted(self):
        self.stand(self.held(), holds=["A1", "A2"])
        self.assertEqual(run("ready", NN), (0, "B1 B3\n"))
        # Lifted, B2 never joins stage A, whose missions all stopped.
        self.assertEqual(run("lift", NN, "B2", "A2"), (0, "B2's hold behind A2 lifted.\nB2 stays in stage B, its letter.\n"))
        self.assertNotIn("needs", missions_of(self.disk())["B2"])
        self.assertEqual(run("ready", NN), (0, "B1 B2 B3\n"))

    # Guards: a renumbering of the saved plan losing a mission, or pointing a need at the wrong one
    def test_moving_up_deletes_the_entry_and_renumbers(self):
        p = self.held()
        ran(p["stages"][0]["missions"][1], RUNS)
        self.stand(p)
        code, said = run("lift", NN, "B2", "A2")
        self.assertEqual(code, 0, said)
        p = self.disk()
        self.assertEqual([[m["id"] for m in s["missions"]] for s in p["stages"]], [["A1", "A2", "A3"], ["B1", "B2"], ["C1"]])
        up = missions_of(p)["A3"]
        self.assertEqual(up["name"], "work b2")
        self.assertNotIn("needs", up)
        self.assertEqual(up["file"], ".claude/state/sessions/20/missions/A3-work.md")
        self.assertEqual(missions_of(p)["B2"]["name"], "work b3")
        self.assertEqual(missions_of(p)["C1"]["needs"], [{"on": "B2", "result": "r"}])
        self.assertIn("B2 → A3", said)
        self.assertIn("B3 → B2", said)


class ALaunchedMission(World):
    # Guards: a queued or launched mission renumbered, cut from its session and its answer
    def test_a_launched_mission_never_moves(self):
        p = plan([mission("A1")], [mission("B1", {"on": "A1", "result": "r"})], [ran(mission("C1"), RUNS)])
        self.stand(p)
        code, said = run("place", NN, "C1")
        self.assertEqual(code, 1)
        self.assertTrue(said.endswith(DONE + "\n"), said)
        self.assertEqual(self.disk(), p)


class TheOpenKindGoesToo(World):
    def open_plan(self) -> dict:
        return plan([ran(mission("A1"), RUNS)], [mission("B1"), mission("B2", {"on": "A1", "result": "r"})], kind="open")

    # Guards: a faulty plan, a mission naming no need, handing its missions out to launch anyway
    def test_ready_refuses_a_faulty_plan_and_writes_nothing(self):
        self.stand(self.open_plan())
        code, said = run("ready", NN)
        self.assertEqual(code, 1)
        self.assertEqual(said.splitlines()[0], "Session 20's plan names a kind, open. Every plan runs by need. "
                                               "Remove the key.")
        self.assertEqual(said.splitlines()[-1], DONE)
        self.assertNotIn("B2", engine().ready(self.open_plan(), set(), set(), []))
        self.assertEqual(self.disk(), self.open_plan())


class PausePoints(unittest.TestCase):
    # Guards: a mission launching past a pause point I have not passed
    def test_a_stage_s_point_holds_every_later_letter_even_one_whose_needs_stopped(self):
        p = plan([ran(mission("A1"), GONE)], ("pause", [ran(mission("B1", {"on": "A1", "result": "r"}), GONE),
                                                        mission("B2", {"on": "A1", "result": "r"})]),
                 [ran(mission("C1", {"on": "B1", "result": "r"}), GONE)], [mission("D1", {"on": "C1", "result": "r"})])
        done = {"A1", "B1", "C1"}
        self.assertEqual(engine().ready(p, done, done, []), ["B2"])
        self.assertEqual(engine().waits(p, "D1", done, done, []), ["stage B's pause point is not passed"])
        self.assertEqual(engine().ready(p, done, done, ["B"]), ["B2", "D1"])


class EdgeAMissionNeedingAStoppedMissionWhoseCheckFailed(World):
    # Guards: a mission launching on top of a needed mission whose check failed
    def test_it_is_never_ready_and_show_says_so(self):
        p = plan([mission("A1")], [ran(mission("B1", {"on": "A1", "result": "r"}), GONE)],
                 [mission("C1", {"on": "B1", "result": "r"})])
        ran(p["stages"][0]["missions"][0], GONE)
        self.stand(p, holds=["A1"])
        self.w.put(NN, "answers/B1.md", "# Fails: its tests are red · read to 2026-11-01T09:00:00\n")
        self.assertEqual(run("ready", NN), (0, "None ready.\n"))
        self.assertIn("C1 waits: B1 stopped, unchecked.", run("show", NN)[1].splitlines())


if __name__ == "__main__":
    unittest.main()
