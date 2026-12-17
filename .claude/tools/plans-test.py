#!/usr/bin/env python3
"""Check lib/plans.py's writes: twenty writers at once lose no change, and no reader meets a plan half written."""

import os
import subprocess
import sys
import tempfile
import unittest

LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib")
sys.path.insert(0, LIB)
import plans  # noqa: E402
import registry  # noqa: E402

# One writer: stamps its own mission, and says whether its read met an empty plan.
WRITER = """
import sys
sys.path.insert(0, sys.argv[1])
import plans, registry
registry.WORK, i = sys.argv[2], int(sys.argv[3])
def stamp(p):
    if not p.get("stages"):
        print("empty")
        return False
    p["stages"][0]["missions"][i]["queued"] = "now"
plans.change("10", stamp)
"""


class Writes(unittest.TestCase):
    # Guards: writers at once overwriting a plan lost 61 of 200 changes. Each writer is its own
    # process, as a team lead's queue and its sessions' claims are.
    def test_twenty_writers_at_once_lose_nothing(self):
        with tempfile.TemporaryDirectory() as work:
            registry.WORK = work
            os.makedirs(registry.folder("10"))
            for _ in range(5):
                plans.save("10", {"stages": [{"name": "A", "missions": [
                    {"id": f"A{i}", "name": f"m{i}"} for i in range(20)]}]})
                runs = [subprocess.Popen([sys.executable, "-c", WRITER, LIB, work, str(i)],
                                         stdout=subprocess.PIPE, text=True) for i in range(20)]
                said = "".join(r.communicate()[0] for r in runs)
                self.assertNotIn("empty", said)
                kept = [m for m in plans.plan("10")["stages"][0]["missions"] if m.get("queued")]
                self.assertEqual(len(kept), 20)
            self.assertEqual([n for n in os.listdir(registry.folder("10")) if n != plans.PLAN], [])


class Names(unittest.TestCase):
    # Guards: a mission's number read as a seat's, and an id shown where its plan holds numbers;
    # "our page's review" never matched its seat, 52-c2-our-pages, so the
    # scheduler launched mission C2 a second time.
    def test_a_mission_reads_by_its_number_and_its_name_finds_its_seat(self):
        self.assertEqual(plans.tag({"id": "B5", "name": "search asks"}), "mission B5")
        self.assertEqual(plans.tag({"id": "AC", "name": "search account"}), "mission AC")
        self.assertEqual(plans.tag({"id": "B5", "no": 5, "name": "search asks"}), "mission 05")
        self.assertEqual(plans.tag({"id": "Q2", "no": 103, "name": "sign up step"}), "mission 103")
        with tempfile.TemporaryDirectory() as work:
            registry.WORK = work
            for nn, more in (("10", {}), ("40", {"no": 5})):
                os.makedirs(registry.folder(nn))
                plans.save(nn, {"stages": [{"name": "Stage A", "missions": [{"id": "B5", "name": "search asks", **more}]}]})
            owned = {"13": ("10", "B5"), "45": ("40", "B5")}
            self.assertEqual([plans.label(n, owned) for n in ("13", "45", "07")], ["13 · mission B5", "45 · mission 05", "07"])
            self.assertEqual(plans.called("13", "10", owned), "mission B5")
            self.assertEqual(plans.called("45", "40", owned), "mission 05")
            self.assertEqual(plans.called("45", "10", owned), "team 40's mission 05")

        queued = "2026-12-04T13:00:00"
        held = {"50": {"title": "50-night-three", "claimed": queued},
                "52": {"title": "52-c2-our-pages", "claimed": "2026-12-04T13:01:00"},
                "57": {"title": "57-b7-holders-link", "claimed": "2026-12-04T13:02:00"}}
        for k, name, seat in (("C2", "our page's review", "52"), ("B7", "holder’s link page", "57")):
            m = {"id": k, "name": name, "queued": queued}
            self.assertEqual(plans.found(m, held, "50"), {"session": seat, "title": held[seat]["title"]})
        with tempfile.TemporaryDirectory() as work:
            registry.WORK = work
            os.makedirs(registry.folder("50"))
            plans.save("50", {"stages": [{"name": "Stage C", "missions": [
                {"id": "C2", "name": "our page's review", "queued": queued}]}]})
            # Its session holds its title: the scheduler takes it, and launches no second.
            self.assertEqual(plans.owners(held), {"52": ("50", "C2")})


if __name__ == "__main__":
    unittest.main()
