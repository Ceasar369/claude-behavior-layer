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


def numbered(p: dict) -> dict:
    """Plan P, each mission holding its number, 1 upward in the plan's order, and a name of its own."""
    for no, m in enumerate((m for s in p["stages"] for m in s["missions"]), 1):
        m.setdefault("no", no)
        if m["name"] == f"work {m['id'].lower()}":
            m["name"] = f"work {WORDS[no - 1]}"
    return p


WORDS = ("apple", "birch", "cedar", "delta", "ember", "fjord", "grove", "heron", "inlet", "jetty", "kelp", "larch")


class APlanHoldingNumbers(World):
    # Guards: the 2 December move, 90 missions renamed because seven sat one stage late by the cap
    def test_a_stage_holds_every_mission_its_waits_give_with_no_cap(self):
        eleven = [mission(f"A{i}") for i in range(1, 12)]
        self.assertIn("A10 sits in stage A and names no need, and its first stage with room is B.",
                      " ".join(engine().faults(plan(eleven), NN)))
        self.assertEqual(engine().faults(numbered(plan([mission(f"A{i}") for i in range(1, 12)])), NN), [])

    # Guards: a letter moving with no wait changed, as H2 came to sit under I
    def test_a_letter_counts_from_the_plans_start_even_past_a_stopped_stage(self):
        p = plan([ran(mission("A1"), GONE)], [mission("B1", {"on": "A1", "result": "r"}), mission("B2")])
        self.assertEqual(engine().letters(p, {"A1"})["B2"], "B")
        self.assertEqual(engine().letters(numbered(p), {"A1"})["B2"], "A")
        self.assertEqual(engine().letter(26), "AA")

    # Guards: a move renaming a mission, its file and every need naming it
    def test_a_move_keeps_every_id_and_file(self):
        p = numbered(plan([mission("A1")], [mission("B1", {"on": "A1", "result": "r"})],
                          [mission("C1", {"on": "A1", "result": "r"}), mission("C2", {"on": "C1", "result": "r"})]))
        self.stand(p)
        self.assertEqual(run("place", NN, "C1"), (0, "mission 03 moves to stage B, its letter. Its id stays C1.\n"))
        now = self.disk()
        self.assertEqual([[m["id"] for m in s["missions"]] for s in now["stages"]], [["A1"], ["B1", "C1"], ["C2"]])
        self.assertEqual(missions_of(now)["C1"]["file"], ".claude/state/sessions/20/missions/C1-work.md")
        self.assertEqual(missions_of(now)["C2"]["needs"], [{"on": "C1", "result": "r"}])
        self.assertEqual(run("place", NN, "C1"), (0, "mission 03 stays in stage B, its letter.\n"))

    # Guards: a plan restaged by hand, one mission at a time
    def test_place_with_no_id_restages_the_whole_plan_and_refuses_one_without_numbers(self):
        p = plan([mission("A1")], [], [mission("C1", {"on": "A1", "result": "r"}), mission("C2")],
                 [mission("D1", {"on": "C1", "result": "r"})])
        self.stand(p)
        code, said = run("place", NN)
        self.assertEqual((code, said.splitlines()[-1]), (1, DONE))
        self.stand(numbered(p))
        code, said = run("place", NN)
        self.assertEqual(code, 0, said)
        self.assertEqual([[m["id"] for m in s["missions"]] for s in self.disk()["stages"]],
                         [["A1", "C2"], ["C1"], ["D1"]])
        self.assertEqual(run("check", NN), (0, "Session 20's plan names every need.\n"))

    # Guards: two missions answering to one number, and a name that reads cut
    def test_a_number_names_one_mission_and_a_name_reads_whole(self):
        p = numbered(plan([mission("A1"), mission("A2"), mission("A3"), mission("A4"), mission("A5")]))
        ms = missions_of(p)
        ms["A2"]["no"] = 1
        del ms["A3"]["no"]
        ms["A4"]["name"] = "callers and the"
        ms["A5"]["name"] = "one two three four five six"
        self.assertEqual(engine().faults(p, NN), [
            "A2 and A1 both hold mission 01. A number names one mission, for life.",
            "A3 holds no number. Each mission of a plan holding numbers keeps one, for life: the next free is 06.",
            "mission 04's name, “callers and the”, ends on “the”. A name reads whole.",
            "mission 05's name, “one two three four five six”, runs past five words.",
        ])
        twin = numbered(plan([mission("A1", name="check open a door"), mission("A2", name="check open a file")]))
        self.assertEqual(engine().faults(twin, NN), [
            "mission 02 and mission 01 would both name their session check-open-a. "
            "Their names differ within their first three words."])

    # Guards: three checks waiting alike, each paying a session's start
    def test_checks_that_wait_alike_fold_by_threes(self):
        checks = [mission(f"B{i}", {"on": "A1", "result": "r"}, name=f"check part {w}")
                  for i, w in enumerate(("one", "two", "three", "four"), 1)]
        apart = mission("B5", {"on": "A1", "result": "r"}, name="check part five")
        builder = mission("B6", {"on": "A1", "result": "r"}, name="build part six")
        p = numbered(plan([mission("A1")], checks + [apart, builder], [mission("C1", {"on": "B5", "result": "r"})]))
        self.assertEqual(engine().folds(p), [["B1", "B2", "B3"]])
        self.stand(p)
        self.assertEqual(run("folds", NN), (0, "mission 02, mission 03 and mission 04 fold into one session: "
                                               "each waits on mission 01, and nothing waits on them.\n"
                                               "1 fold spares 2 sessions.\n"))

    # Guards: a fold of three offered a fourth check, and a folded mission's number handed out again
    def test_a_fold_keeps_the_numbers_it_took_and_takes_no_more(self):
        folded = mission("B1", {"on": "A1", "result": "r"}, name="check part one", folded=[3, 4])
        late = mission("B4", {"on": "A1", "result": "r"}, name="check part four", no=5)
        p = numbered(plan([mission("A1")], [folded, late]))
        self.assertEqual(missions_of(p)["B1"]["no"], 2)
        self.assertEqual(engine().folds(p), [])
        self.assertEqual(engine().faults(p, NN), [])
        missions_of(p)["B4"]["no"] = 4
        self.assertEqual(engine().faults(p, NN), ["B4 and B1 both hold mission 04. A number names one mission, for life."])
        del missions_of(p)["B4"]["no"]
        self.assertIn("the next free is 05.", engine().faults(p, NN)[0])

    # Guards: a plan judged by its count of missions, where two long ones outlast three short
    def test_the_longest_chain_is_counted_in_minutes(self):
        p = numbered(plan([mission("A1", effort="high"), mission("A2", effort="medium")],
                          [mission("B1", {"on": "A1", "result": "r"}, effort="high"),
                           mission("B2", {"on": "A2", "result": "r"}, effort="medium")],
                          [mission("C1", {"on": "B2", "result": "r"}, effort="medium")]))
        self.assertEqual(engine().chain(p), (50, ["A1", "B1"]))
        self.assertEqual(engine().chain(p, {"A1", "B1"}), (45, ["A2", "B2", "C1"]))
        self.stand(p)
        code, out = run("chain", NN)
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), ["Session 20's longest chain: 2 missions, about 50 minutes.",
                                            "mission 01 · A1 · high · 25 minutes",
                                            "mission 03 · B1 · high · 25 minutes",
                                            "  needs mission 01, A1 · result: r"])

    # Guards: two small missions in line, each paying its own launch, check and read-in
    def test_two_small_missions_in_line_merge_and_no_other_pair(self):
        med = {"effort": "medium"}
        p = numbered(plan([mission("A1", **med), mission("A2", **med), mission("A3", effort="high"), mission("A4", **med)],
                          [mission("B1", {"on": "A1", "result": "r"}, **med),
                           mission("B2", {"on": "A2", "result": "r"}, **med),
                           mission("B3", {"on": "A2", "result": "r"}, **med),
                           mission("B4", {"on": "A3", "result": "r"}, **med),
                           mission("B5", {"on": "A4", "result": "r"}, name="check delta", **med)]))
        self.assertEqual(engine().lines(p), [["A1", "B1"]])
        self.stand(p)
        self.assertEqual(run("folds", NN), (0, "No checks wait alike: nothing folds.\n"
                                               "mission 01 and mission 05 run in line, both small: "
                                               "they merge into one session.\n"))

    # Guards: a wait by a shared file alone, hiding what the later mission really uses
    def test_a_plan_holding_seams_refuses_a_file_need_naming_a_file_alone(self):
        p = plan([mission("A1")], [mission("B1", {"on": "A1", "file": "code/x.ts"})])
        self.assertEqual(engine().faults(p, NN), [])
        p["seams"] = []
        self.assertTrue(engine().faults(p, NN)[0].startswith("B1's need on A1 names a file alone."))
        missions_of(p)["B1"]["needs"][0]["both"] = "the function `end`"
        self.assertEqual(engine().faults(p, NN), [])
        p["seams"] = [{"file": "code/x.ts", "missions": ["A1", "Z9"], "split": "A1: its routes. Z9: its own."}]
        self.assertEqual(engine().faults(p, NN), ["Seam 1 names Z9, and the plan holds no Z9."])
        p["seams"] = [{"file": "code/x.ts", "missions": ["A1"], "split": ""}]
        self.assertEqual(len(engine().faults(p, NN)), 2)
        p["seams"] = []
        missions_of(p)["A1"]["migration"] = missions_of(p)["B1"]["migration"] = 730
        self.assertEqual(engine().faults(p, NN),
                         ["B1 and A1 both hold migration 730. A migration number names one mission."])


if __name__ == "__main__":
    unittest.main()
