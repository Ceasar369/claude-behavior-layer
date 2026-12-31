#!/usr/bin/env python3
"""Reason: a ruled flow. Checks what the needs engine, lib/needs.py and tools/needs.py, keeps from launching, on lib/trial.py's made-up folder."""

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
    """Stages from lists of missions, lettered A, B, C; a stage given as ("pause", [...]) carries a pause point."""
    out = []
    for i, s in enumerate(stages):
        pause, ms = (True, s[1]) if isinstance(s, tuple) else (False, s)
        out.append({"name": f"Stage {chr(65 + i)}", "missions": ms, **({"pause": True} if pause else {})})
    return {**more, "stages": out}


# A mission's session, as the made-up folder stands it. A session with no folder there
# has stopped, so a mission it ran is stopped. A session with a folder runs.
GONE = {"session": "41", "title": "41-gone", "queued": "2026-11-01T08:00:00"}
RUNS = {"session": "11", "title": "11-trial-work", "queued": "2026-11-01T08:59:00"}


def ran(m: dict, how: dict) -> dict:
    m.update(how)
    return m


def missions_of(p: dict) -> dict:
    return {m["id"]: m for s in p["stages"] for m in s["missions"]}


def held() -> dict:
    """An order of mine naming no need: B2 held behind A2 by my word."""
    return plan([ran(mission("A1"), GONE), ran(mission("A2"), GONE)],
                [mission("B1", {"on": "A1", "result": "r"}), mission("B2", {"on": "A2", "word": "after A2"}),
                 mission("B3", {"on": "A1", "result": "r"})],
                [mission("C1", {"on": "B3", "result": "r"})])


def with_numbers(p: dict) -> dict:
    """Plan P, each mission holding its number, 1 upward in the plan's order, and a name of its own."""
    for no, m in enumerate((m for s in p["stages"] for m in s["missions"]), 1):
        m.setdefault("no", no)
        if m["name"] == f"work {m['id'].lower()}":
            m["name"] = f"work {WORDS[no - 1]}"
    return p


WORDS = ("apple", "birch", "cedar", "delta", "ember", "fjord", "grove", "heron", "inlet", "jetty", "kelp", "larch")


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


class Launching(World):
    # Guards: a mission held by my word launching before I lift the hold; a faulty
    # plan, a mission naming no need, handing its missions out to launch anyway;
    # a mission launching past a pause point I have not passed; a mission
    # launching on top of a needed mission whose check failed.
    def test_ready_gives_only_what_its_needs_holds_and_pauses_allow(self):
        # A hold by my word ends once its mission stopped, checked: B2 sat held after A2 had passed.
        self.stand(held(), holds=["A1"])
        self.assertEqual(run("ready", NN), (0, "B1 B3\n"))
        self.stand(held(), holds=["A1", "A2"])
        self.assertEqual(run("ready", NN), (0, "B1 B2 B3\n"))
        # Lifted, B2 joins stage A, its count of waits, though its missions all stopped. Its id stays.
        self.assertEqual(run("lift", NN, "B2", "A2"), (0, "B2's hold behind A2 lifted.\nmission B2 moves to stage A. Its id stays B2.\n"))
        self.assertNotIn("needs", missions_of(self.disk())["B2"])
        self.assertEqual(run("ready", NN), (0, "B2 B1 B3\n"))

        def open_plan():
            return plan([ran(mission("A1"), RUNS)], [mission("B1"), mission("B2", {"on": "A1", "result": "r"})], kind="open")
        self.stand(open_plan())
        code, said = run("ready", NN)
        self.assertEqual(code, 1)
        self.assertEqual(said.splitlines()[0], "Session 20's plan names a kind, open. Every plan runs by need. "
                                               "Remove the key.")
        self.assertEqual(said.splitlines()[-1], DONE)
        self.assertNotIn("B2", engine().ready(open_plan(), set(), set(), []))
        self.assertEqual(self.disk(), open_plan())

        p = plan([ran(mission("A1"), GONE)], ("pause", [ran(mission("B1", {"on": "A1", "result": "r"}), GONE),
                                                        mission("B2", {"on": "A1", "result": "r"})]),
                 [ran(mission("C1", {"on": "B1", "result": "r"}), GONE)], [mission("D1", {"on": "C1", "result": "r"})])
        done = {"A1", "B1", "C1"}
        self.assertEqual(engine().ready(p, done, done, []), ["B2"])
        self.assertEqual(engine().waits(p, "D1", done, done, []), ["stage B's pause point is not passed"])
        self.assertEqual(engine().ready(p, done, done, ["B"]), ["B2", "D1"])

        p = plan([mission("A1")], [ran(mission("B1", {"on": "A1", "result": "r"}), GONE)],
                 [mission("C1", {"on": "B1", "result": "r"})])
        ran(p["stages"][0]["missions"][0], GONE)
        self.stand(p, holds=["A1"])
        self.w.put(NN, "answers/B1.md", "# Fails: its tests are red · read to 2026-11-01T09:00:00\n")
        self.assertEqual(run("ready", NN), (0, "None ready.\n"))
        self.assertIn("C1 waits: B1 stopped, unchecked.", run("show", NN)[1].splitlines())

        # Guards: a stage launched while its writer still writes the next: AB has no file yet.
        p = plan([mission("AA", files=2), mission("AB", files=2)])
        for k, m in missions_of(p).items():
            m["file"] = os.path.join(self.w.work, NN, "missions", f"{k}-work.md")
        self.stand(p)
        self.w.put(NN, "missions/AA-work.md", "# AA\n")
        self.assertEqual(run("ready", NN), (0, "AA\n"))
        self.assertIn("AB waits: AB's mission file is not written yet.", run("show", NN)[1].splitlines())

    # Guards: a later part's mission, agreed with the plan, written or launched
    # before the part it needs is built; a part I have not ruled holding missions.
    def test_a_later_parts_mission_is_written_and_launched_once_its_part_is_built(self):
        parts = [{"part": 1, "name": "a member's call", "builds": "the members call"},
                 {"part": 2, "name": "a member's photo", "builds": "the photo page", "needs": [1]},
                 {"part": 3, "name": "a member's export", "builds": "the export", "needs": [1, 2]},
                 {"part": 4, "name": "a member's email", "ruled": False}]
        p = plan([mission("AA", files=2, part=1), mission("AK", files=2, part=2), mission("AL", files=2, part=3)],
                 [mission("BA", {"on": "AA", "result": "r"}, files=2, part=1)], parts=parts, narrow="r")
        for k, m in missions_of(p).items():
            m["file"] = os.path.join(self.w.work, NN, "missions", f"{k}-work.md")
        self.stand(p)
        self.w.put(NN, "missions/AA-work.md", "# AA\n")
        self.assertEqual(run("write", NN), (0, "BA\n"))
        self.assertEqual(run("parts", NN)[1].splitlines(), [
            "Part 1 · a member's call · builds the members call · planned",
            "Part 2 · a member's photo · builds the photo page · planned · written once part 1 is built",
            "Part 3 · a member's export · builds the export · planned · written once parts 1 and 2 are built",
            "Part 4 · a member's email · to rule"])
        # Agreed, its file written early by mistake: it still waits on its part.
        self.w.put(NN, "missions/AK-work.md", "# AK\n")
        self.assertEqual(run("ready", NN), (0, "AA\n"))
        self.assertIn("AK waits: part 1 is not built yet.", run("show", NN)[1].splitlines())

        for k in ("AA", "BA"):
            ran(missions_of(p)[k], GONE)
        self.stand(p, holds=["AA", "BA"])
        self.assertEqual(run("ready", NN), (0, "AK\n"))
        self.assertEqual(run("write", NN), (0, "None to write now.\n"))
        self.assertEqual(run("parts", NN)[1].splitlines()[:2], [
            "Part 1 · a member's call · builds the members call · built",
            "Part 2 · a member's photo · builds the photo page · planned"])
        # Two small missions in line, of two parts, never merge.
        line = plan([mission("AA", effort="medium", part=1)],
                    [mission("BA", {"on": "AA", "result": "r"}, effort="medium", part=2)], parts=parts)
        self.assertEqual(engine().lines(line), [])

        wrong = plan([mission("AA", files=2), mission("AB", files=2, part=4), mission("AC", files=2, part=9)],
                     parts=parts + [{"part": 5, "name": "x", "builds": "y", "needs": [8]}])
        self.stand(wrong)
        code, said = run("check", NN)
        self.assertEqual(code, 1)
        for line in ("AA names no part. Each mission of a plan in parts names its part.",
                     "AB sits in part 4, which is still to rule. A part not ruled holds no mission.",
                     "AC sits in part 9, and the plan holds no part 9.",
                     "Part 5 needs part 8, and the plan holds no part 8."):
            self.assertIn(line, said.splitlines())


class Rewriting(World):
    # Guards: a queued or launched mission moved, cut from its session and its
    # answer; a move renaming a mission, its file and every need naming it; a
    # plan restaged by hand, one mission at a time.
    def test_a_move_keeps_every_mission_id_file_and_need(self):
        p = plan([mission("A1")], [mission("B1", {"on": "A1", "result": "r"})], [ran(mission("C1"), RUNS)])
        self.stand(p)
        code, said = run("place", NN, "C1")
        self.assertEqual(code, 1)
        self.assertTrue(said.endswith(DONE + "\n"), said)
        self.assertEqual(self.disk(), p)

        p = with_numbers(plan([mission("A1")], [mission("B1", {"on": "A1", "result": "r"})],
                          [mission("C1", {"on": "A1", "result": "r"}), mission("C2", {"on": "C1", "result": "r"})]))
        self.stand(p)
        self.assertEqual(run("place", NN, "C1"), (0, "mission 03 moves to stage B. Its id stays C1.\n"))
        now = self.disk()
        self.assertEqual([[m["id"] for m in s["missions"]] for s in now["stages"]], [["A1"], ["B1", "C1"], ["C2"]])
        self.assertEqual(missions_of(now)["C1"]["file"], ".claude/state/sessions/20/missions/C1-work.md")
        self.assertEqual(missions_of(now)["C2"]["needs"], [{"on": "C1", "result": "r"}])
        self.assertEqual(run("place", NN, "C1"), (0, "mission 03 stays in stage B.\n"))

        p = plan([mission("A1")], [], [mission("C1", {"on": "A1", "result": "r"}), mission("C2")],
                 [mission("D1", {"on": "C1", "result": "r"})])
        self.stand(p)
        code, said = run("place", NN)
        self.assertEqual(code, 0, said)
        self.assertEqual([[m["id"] for m in s["missions"]] for s in self.disk()["stages"]],
                         [["A1", "C2"], ["C1"], ["D1"]])
        self.assertEqual(run("check", NN), (0, "Session 20's plan names every need.\n"))


class APlanHoldingNumbers(World):
    # Guards: a move renaming 90 missions; a letter moving with no
    # wait changed, as H2 came to sit under I; item 129: a stage past its team's
    # nine seats, in a plan written before pairs.
    def test_a_stage_follows_waits_and_holds_nine_at_most(self):
        for p in (plan([mission(f"A{i}") for i in range(1, 12)]),
                  with_numbers(plan([mission(f"A{i}") for i in range(1, 12)]))):
            self.assertIn("A10 sits in stage A and names no need, and its first stage with room is B.",
                          " ".join(engine().faults(p, NN)))

        p = plan([ran(mission("A1"), GONE)], [mission("B1", {"on": "A1", "result": "r"}), mission("B2")])
        self.assertEqual(engine().letters(p, {"A1"})["B2"], "A")
        self.assertEqual(engine().letters(with_numbers(p), {"A1"})["B2"], "A")
        self.assertEqual(engine().letter(26), "AA")

    # Guards: a check that crashed on a mission with a need, sat in a wrong stage, too early or too late.
    def test_a_mission_with_a_need_in_a_wrong_stage_is_told_its_place(self):
        need = {"on": "A1", "result": "r"}
        self.stand(plan([mission("A1"), mission("A2", need)], [mission("B1", need)], [mission("C1", need)]))
        code, said = run("check", NN)
        self.assertEqual(code, 1)
        self.assertIn("A2 sits in stage A and needs A1, of stage A. It belongs in stage B.", said)
        self.assertIn("C1 sits in stage C, and its needs end in stage A. It belongs in stage B.", said)

    # Guards: item 125: a new plan's missions named by two letters, never
    # handed out twice, and its stages by number; a plan written before
    # pairs keeping its ids, A1, and its letters until it ends.
    def test_a_new_plan_takes_aa_and_numbers_its_stages(self):
        self.stand({"stages": []})
        self.assertEqual(run("pair", NN), (0, "AA\n"))
        p = plan([mission("AA")], [mission("AB", {"on": "AA", "result": "r"})])
        self.stand(p)
        self.assertEqual(run("pair", NN), (0, "AC\n"))
        self.assertEqual(run("check", NN), (0, "Session 20's plan names every need.\n"))
        self.assertEqual(engine().letters(p), {"AA": "1", "AB": "2"})
        self.assertIn("mission AB · stage 2 · waiting", run("show", NN)[1].splitlines())
        missions_of(p)["AA"]["folded"] = ["AC"]
        self.assertEqual(engine().pair(p), "AD")
        p["stages"][1]["missions"].append(mission("AC", {"on": "AA", "result": "r"}))
        self.assertIn("Two missions hold AC. A pair names one mission, for life: the next free is BA.",
                      engine().faults(p, NN))
        self.stand(with_numbers(plan([mission("A1")])))
        self.assertEqual(run("pair", NN), (0, "Session 20's plan was written before pairs: it keeps its ids until it ends.\n"))
        self.assertEqual(engine().letters(with_numbers(plan([mission("A1")]))), {"A1": "A"})

    # Guards: a first plan of twelve missions needing nothing, all in stage 1;
    # a mission added once the plan runs, named as if planned; a move renaming a mission.
    def test_a_first_plan_holds_nine_a_stage_and_an_added_mission_starts_at_j(self):
        p = {"stages": []}
        for _ in range(30):
            k = engine().pair(p)
            while len(p["stages"]) <= ord(k[0]) - 65:
                p["stages"].append({"name": f"Stage {len(p['stages']) + 1}", "missions": []})
            p["stages"][ord(k[0]) - 65]["missions"].append(mission(k, name=f"part {k.lower()} work"))
        nine = lambda f: [f"{f}{chr(c)}" for c in range(65, 74)]
        named = [[m["id"] for m in s["missions"]] for s in p["stages"]]
        self.assertEqual(named, [nine("A"), nine("B"), nine("C"), ["DA", "DB", "DC"]])
        self.assertEqual(engine().faults(p, NN), [])
        self.stand(p)
        # Stages 1 to 3 hold their nine: one needing nothing, or a stage 2 mission, takes stage 4's next.
        self.assertEqual(run("pair", NN), (0, "DD\n"))
        self.assertEqual(run("pair", NN, "BA"), (0, "DD\n"))
        self.assertEqual(run("pair", NN, "ZZ"), (1, f"The plan holds no ZZ.\n{DONE}\n"))
        # Once a mission launched, an added one starts at J, in the earliest stage its needs allow.
        missions_of(p)["AA"]["session"] = "21"
        self.assertEqual(engine().pair(p), "AJ")
        self.assertEqual(engine().pair(p, ["AA"]), "BJ")
        self.assertEqual(engine().pair(p, ["CA"]), "DJ")
        p["stages"][0]["missions"].append(mission("AJ"))
        p["stages"][1]["missions"].append(mission("BJ", {"on": "AA", "result": "r"}))
        self.assertEqual(engine().faults(p, NN), [])
        self.assertEqual(engine().pair(p), "AK")
        # A mission moved keeps its first letter: CA, its need gone, sits in stage 2.
        q = plan([mission(f"A{c}") for c in "ABCDEFGHI"], [mission("BA")], [mission("CA")])
        self.stand(q)
        self.assertEqual(run("place", NN, "CA"), (0, "mission CA moves to stage 2. Its id stays CA.\n"))
        self.assertEqual(run("check", NN), (0, "Session 20's plan names every need.\n"))
        # A plan written in one run of pairs keeps its names, and a new mission takes its stage's letter.
        self.stand(plan([mission("AA")], [mission("AB", {"on": "AA", "result": "r"})]))
        self.assertEqual(run("pair", NN, "AA"), (0, "BA\n"))
        # Stage 26 is the last a letter names.
        chain = plan(*[[mission(f"{chr(65 + i)}A", *([{"on": f"{chr(64 + i)}A", "result": "r"}] if i else []))]
                       for i in range(26)])
        self.assertEqual(engine().pair(chain, ["ZA"]), "")

    # Guards: two missions answering to one number, and a name that reads cut; a fold
    # of three offered a fourth check, and a folded mission's number handed out again;
    # a wait by a shared file alone, hiding what the later mission really uses.
    def test_faults_refuse_a_shared_number_a_cut_name_and_a_file_alone(self):
        p = with_numbers(plan([mission("A1"), mission("A2"), mission("A3"), mission("A4"), mission("A5")]))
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
        twin = with_numbers(plan([mission("A1", name="check open a door"), mission("A2", name="check open a file")]))
        self.assertEqual(engine().faults(twin, NN), [
            "mission 02 and mission 01 would both name their session check-open-a. "
            "Their names differ within their first three words."])

        folded = mission("B1", {"on": "A1", "result": "r"}, name="check part one", folded=[3, 4])
        late = mission("B4", {"on": "A1", "result": "r"}, name="check part four", no=5)
        p = with_numbers(plan([mission("A1")], [folded, late]))
        self.assertEqual(missions_of(p)["B1"]["no"], 2)
        self.assertEqual(engine().folds(p), [])
        self.assertEqual(engine().faults(p, NN), [])
        missions_of(p)["B4"]["no"] = 4
        self.assertEqual(engine().faults(p, NN), ["B4 and B1 both hold mission 04. A number names one mission, for life."])
        del missions_of(p)["B4"]["no"]
        self.assertIn("the next free is 05.", engine().faults(p, NN)[0])

        p = plan([mission("A1")], [mission("B1", {"on": "A1", "file": ".claude/lib/needs.py"})])
        self.assertEqual(engine().faults(p, NN), [])
        p["seams"] = []
        self.assertTrue(engine().faults(p, NN)[0].startswith("B1's need on A1 names a file alone."))
        missions_of(p)["B1"]["needs"][0]["both"] = "the function `faults`"
        self.assertEqual(engine().faults(p, NN), [])
        p["seams"] = [{"file": "code/x.ts", "missions": ["A1", "Z9"], "split": "A1: its routes. Z9: its own."}]
        self.assertEqual(engine().faults(p, NN), ["Seam 1 names Z9, and the plan holds no Z9."])
        p["seams"] = [{"file": "code/x.ts", "missions": ["A1"], "sessions": ["06"], "split": "A1: its routes. 06: its press."}]
        self.assertEqual(engine().faults(p, NN), [])
        p["seams"] = [{"file": "code/x.ts", "missions": ["A1"], "split": ""}]
        self.assertEqual(len(engine().faults(p, NN)), 2)
        p["seams"] = []
        missions_of(p)["A1"]["migration"] = missions_of(p)["B1"]["migration"] = 730
        self.assertEqual(engine().faults(p, NN),
                         ["B1 and A1 both hold migration 730. A migration number names one mission."])

    # Guards: one mission of 131 files, timed 25 minutes by its effort, still at work past 50.
    def test_a_mission_past_its_files_is_refused_until_it_is_cut(self):
        big = "AA writes 41 files, past 40. Cut it: pieces sharing no file run side by side."
        p = plan([mission("AA", files=41), mission("AB", files=40), mission("AC")])
        self.assertEqual(engine().faults(p, NN), [big, "AC names no count of the files it writes, as `files`."])
        # Once a mission launched, one added without a count still goes out; a launched one is never refused.
        p["stages"][0]["missions"].append(ran(mission("AD", files=131), RUNS))
        self.assertEqual(engine().faults(p, NN), [big])
        # A plan counting none was written before counts: it runs to its end.
        self.assertEqual(engine().faults(plan([mission("AA"), mission("AB")]), NN), [])

    # Guards: a first stage of three missions, six others waiting on a piece one of them alone decided.
    def test_a_first_stage_short_of_nine_says_what_holds_it(self):
        on = {"on": "AA", "result": "Search totals"}
        p = plan([mission("AA", files=32), mission("AB", files=20)],
                 [mission("BA", on, files=4), mission("BB", on, files=8)])
        self.assertEqual(engine().faults(p, NN), [
            "Stage 1 holds 2 missions, and BA and BB wait on AA. Settle the piece they share in the plan, as a seam, "
            "and drop their needs. Or say what truly holds them, as the plan's `narrow`."])
        self.assertEqual(engine().faults({**p, "narrow": "BA and BB mend the tests AA breaks."}, NN), [])
        # Once a mission launched, the plan runs as it was checked.
        ran(missions_of(p)["AA"], RUNS)
        self.assertEqual(engine().faults(p, NN), [])
        # Nothing waits behind it, or nine start: nothing to settle.
        self.assertEqual(engine().faults(plan([mission("AA", files=3)]), NN), [])
        nine = [mission(f"A{c}", files=2) for c in "ABCDEFGHI"]
        self.assertEqual(engine().faults(plan(nine, [mission("BA", on, files=4)]), NN), [])

    # Guards: one session's whole area, 142 files, refused until cut; two areas refused as a stage short of nine.
    def test_a_checklist_mission_passes_its_files_and_a_stage_of_areas_its_width(self):
        area = mission("AA", files=142, checklist=True)
        p = plan([area, mission("AB", files=12, checklist=True)],
                 [mission("BA", {"on": "AA", "result": "its code, to document"}, files=9)])
        self.assertEqual(engine().faults(p, NN), [])
        self.assertEqual(engine().uneven(p["stages"][0]["missions"]), (0, 0, [], ""))
        # A builder without the mark is refused: every tool would read it as a small mission.
        self.assertEqual(engine().faults(plan([mission("AA", files=12, protocol="protocol-a-server-mission")]), NN),
                         ["AA builds, and its plan lacks the mark. One session builds each whole area: `checklist`, true."])
        # Beside it, a mission that only tests still takes 40 at most.
        p["stages"][0]["missions"].append(mission("AC", files=41))
        self.assertTrue(engine().faults(p, NN)[0].startswith("AC writes 41 files, past 40."))

    # Guards: a plan waiting on shared files, no
    # function both rewrote; a result naming a path alone hid the same wait.
    def test_a_file_need_names_a_function_its_file_holds(self):
        need = {"on": "A1", "file": ".claude/lib/needs.py", "both": "the function `never_held_here`"}
        p = plan([mission("A1")], [mission("B1", need)], seams=[])
        self.assertEqual(engine().faults(p, NN), [
            "B1's need on A1 names never_held_here, and .claude/lib/needs.py never holds it. "
            "Way through: one mission when both build, a seam when neither does, or no need."])
        need["both"] = "the function `faults`"
        self.assertEqual(engine().faults(p, NN), [])
        missions_of(p)["B1"]["needs"] = [{"on": "A1", "result": "`code/api/src/search.ts`"}]
        self.assertTrue(engine().faults(p, NN)[0].startswith("B1's need on A1 names a path alone as its result"))
        missions_of(p)["B1"]["needs"] = [{"on": "A1", "result": "the Search route's answer shape"}]
        self.assertEqual(engine().faults(p, NN), [])

    # Guards: a plan redrawing the almanac three times,
    # each redraw beside code missions still moving the files its flows cite.
    def test_a_redraw_waits_on_every_mission_but_the_almanacs_own(self):
        redraw = mission("B1", {"on": "A1", "result": "r"}, name="redraw almanac m5")
        recheck = mission("C1", {"on": "B1", "result": "r"}, name="recheck almanac m5")
        p = plan([mission("A1"), mission("A2")], [redraw], [recheck])
        self.assertEqual(engine().faults(p, NN), [
            "B1 redraws the almanac before A2. The almanac redraws once, after code stops moving: "
            "name each as a need of B1."])
        self.assertEqual(engine().faults(p, NN, {"A2"}), [])
        redraw["needs"].append({"on": "A2", "result": "r"})
        self.assertEqual(engine().faults(p, NN), [])
        p = plan([mission("A1")], [mission("B1", {"on": "A1", "result": "r"})],
                 [mission("C1", {"on": "B1", "result": "r"}, name="redraw almanac")])
        self.assertEqual(engine().faults(p, NN), [])

    # Guards: three checks waiting alike, each paying a session's start; a plan judged
    # by its count of missions, where two long ones outlast three short; two small
    # missions in line, each paying its own launch, check and read-in.
    def test_folds_lines_and_the_longest_chain(self):
        checks = [mission(f"B{i}", {"on": "A1", "result": "r"}, name=f"check part {w}")
                  for i, w in enumerate(("one", "two", "three", "four"), 1)]
        apart = mission("B5", {"on": "A1", "result": "r"}, name="check part five")
        builder = mission("B6", {"on": "A1", "result": "r"}, name="build part six")
        p = with_numbers(plan([mission("A1")], checks + [apart, builder], [mission("C1", {"on": "B5", "result": "r"})]))
        self.assertEqual(engine().folds(p), [["B1", "B2", "B3"]])
        self.stand(p)
        self.assertEqual(run("folds", NN), (0, "mission 02, mission 03 and mission 04 fold into one session: "
                                               "each waits on mission 01, and nothing waits on them.\n"
                                               "1 fold spares 2 sessions.\n"))

        p = with_numbers(plan([mission("A1", effort="high"), mission("A2", effort="medium")],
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
                                            "  needs mission 01, A1 · result: r",
                                            "Stage A holds 2 missions, short of nine:",
                                            "  mission 03 needs mission 01, A1 · result: r",
                                            "  mission 04 needs mission 02, A2 · result: r",
                                            "Stage B holds 2 missions, short of nine:",
                                            "  mission 05 needs mission 04, B2 · result: r",
                                            "Stage C holds 1 mission, short of nine: no work is left past it."])

        # Two missions one result holds share its line. A full stage names nothing.
        p = plan([mission(f"A{c}") for c in "ABCDEFGHI"], [mission(k, {"on": "AB", "result": "r"}) for k in ("BA", "BB")])
        self.stand(p)
        self.assertIn("Stage 1 holds 9 missions.\nStage 2 holds 2 missions, short of nine: no work", run("chain", NN)[1])
        p["stages"][0]["missions"].pop()
        self.stand(p)
        self.assertIn("Stage 1 holds 8 missions, short of nine:\n"
                      "  mission BA and mission BB need mission AB · result: r\n", run("chain", NN)[1])

        med = {"effort": "medium"}
        p = with_numbers(plan([mission("A1", **med), mission("A2", **med), mission("A3", effort="high"), mission("A4", **med)],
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


class ATester(World):
    """A plan naming protocols: builders, then the one tester of their stage."""

    SERVER, SCREENS, TESTER = "protocol-a-server-mission", "protocol-a-screens-mission", "protocol-a-final-check"
    MARKED = "- [x] Its code is in.\n  Run: `true` → nothing\n  Shown: nothing.\n"

    def built(self) -> dict:
        """Two builders at work, their tester, and one mission of the next stage."""
        on = lambda k: {"on": k, "result": "its code, to test"}
        p = plan([ran(mission("AA", files=4, protocol=self.SERVER), RUNS),
                  ran(mission("AB", files=30, protocol=self.SCREENS), {**RUNS, "session": "12", "title": "12-other-work"}),
                  mission("AC", on("AA"), on("AB"), files=0, protocol=self.TESTER)],
                 [mission("BA", {"on": "AC", "result": "stage 1, green"}, files=5, protocol=self.SERVER, checklist=True)])
        for k, m in missions_of(p).items():
            m["file"] = os.path.join(self.w.work, NN, "missions", f"{k}-work.md")
            self.w.put(NN, f"missions/{k}-work.md", f"# {k}\n")
        return p

    # Guards: a tester that could never start, since its builders stay open until it is green.
    def test_a_tester_is_ready_once_each_builder_is_marked_never_before(self):
        p = self.built()
        self.assertEqual(engine().faults(p, NN), [])
        self.assertEqual(engine().letters(p), {"AA": "1", "AB": "1", "AC": "1", "BA": "2"})
        self.assertEqual(engine().waits(p, "AC", set(), set(), []), ["AA still runs", "AB still runs"])
        self.w.put(NN, "missions/AA-objectives.md", self.MARKED)
        self.w.put(NN, "missions/AB-objectives.md", self.MARKED + "- [ ] Its walk's steps are written.\n")
        self.assertEqual(engine().waits(p, "AC", set(), set(), []), ["AB still runs"])
        self.w.put(NN, "missions/AB-objectives.md", self.MARKED)
        self.assertEqual(engine().ready(p, set(), set(), []), ["AC"])
        self.assertEqual([engine().tester(p, k) for k in ("AA", "AC", "BA")], ["AC", "", ""])
        # The next stage waits on the tester, marked or not, until it stopped, checked.
        ran(missions_of(p)["AC"], {**RUNS, "session": "19", "title": "19-tester"})
        self.w.put(NN, "missions/AC-objectives.md", self.MARKED)
        self.assertEqual(engine().waits(p, "BA", set(), set(), []), ["AC still runs"])
        self.assertEqual(engine().ready(p, {"AC"}, {"AC"}, []), ["BA"])
        # A plan naming no protocol keeps the old way: a mark frees nothing.
        old = self.built()
        for m in missions_of(old).values():
            del m["protocol"]
        self.assertEqual(engine().waits(old, "AC", set(), set(), []), ["AA still runs", "AB still runs"])
        self.assertEqual(engine().letters(old)["AC"], "2")

    # Guards: a tester named into the next stage, or merged with the builder it tests.
    def test_a_tester_takes_its_stages_letter_and_its_own_session(self):
        p = plan([mission("AA", protocol=self.SERVER), mission("AB", protocol=self.SCREENS)])
        self.stand(p)
        self.assertEqual(run("pair", NN, "AA", "AB", "--tester"), (0, "AC\n"))
        self.assertEqual(run("pair", NN, "AA", "AB"), (0, "BA\n"))
        med = {"effort": "medium"}
        alone = plan([mission("AA", protocol=self.SERVER, **med),
                      mission("AB", {"on": "AA", "result": "r"}, protocol=self.TESTER, **med)])
        self.assertEqual(engine().lines(alone), [])
        self.stand(self.built())
        self.assertIn("  It writes 4 to 30 files a mission: AB holds over twice the smallest, AA.", run("chain", NN)[1].splitlines())

    # Guards: a mission sent to a protocol nobody wrote; a tester launched with nothing to test.
    def test_a_protocol_nobody_wrote_and_a_tester_of_nothing_are_refused(self):
        p = plan([mission("AA", files=1, protocol="protocol-a-phone-check"), mission("AB", files=0, protocol=self.TESTER)])
        got = engine().faults(p, NN)
        self.assertEqual(len(got), 2, got)
        self.assertTrue(got[0].startswith("AA names protocol-a-phone-check, and no mission protocol wears that name."), got)
        self.assertIn(self.SCREENS, got[0])
        self.assertEqual(got[1], "AB tests a stage, and names no mission it tests.")

    # Guards: my next thinking launched before the ruling it stands on, or held until that session stops.
    def test_a_mission_waiting_on_my_ruling_is_ready_once_i_made_it_the_session_still_running(self):
        ruling = "Who sees the draft is settled."
        thinks = {"protocol": plans.THINKING, "files": 0}
        p = plan([ran(mission("AA", **thinks), RUNS)], [mission("BA", {"on": "AA", "ruling": ruling}, **thinks)])
        self.stand(p)
        for k in ("AA", "BA"):
            self.w.put(NN, f"missions/{k}-work.md", f"# {k}\n")
            missions_of(p)[k]["file"] = os.path.join(self.w.work, NN, "missions", f"{k}-work.md")
        self.stand(p)
        marks = lambda seen, kept: self.w.put(NN, "missions/AA-objectives.md",
                                              f"- [{kept}] How long we keep it is settled.\n- [{seen}] {ruling}\n  Yours: my agree\n")
        marks(" ", "x")
        self.assertEqual(run("check", NN), (0, f"Session {NN}'s plan names every need.\n"))
        self.assertEqual(engine().letters(p), {"AA": "1", "BA": "2"})
        self.assertEqual(engine().waits(p, "BA", set(), set(), []), ["AA has not settled: Who sees the draft is settled"])
        self.assertEqual(engine().waits(p, "BA", {"AA"}, {"AA"}, []), ["AA has not settled: Who sees the draft is settled"])
        marks("x", " ")
        self.assertEqual(engine().ready(p, set(), set(), []), ["BA"])
        # A ruling its objectives never hold could never lift.
        missions_of(p)["BA"]["needs"][0]["ruling"] = "Who sees it is settled."
        self.assertIn("BA waits on a ruling AA's objectives never hold", engine().faults(p, NN)[0])
        # A session with no objectives file: my word lifts it.
        os.remove(os.path.join(self.w.work, NN, "missions", "AA-objectives.md"))
        self.stand(p)
        self.assertEqual(engine().faults(p, NN), [])
        self.assertEqual(run("lift", NN, "BA", "AA")[0], 0)
        self.assertNotIn("needs", missions_of(self.disk())["BA"])


if __name__ == "__main__":
    unittest.main()
