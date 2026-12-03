#!/usr/bin/env python3
"""Check lib/plans.py's writes: twenty writers at once lose no change, and no reader meets a plan half written.

On 20 November, twenty writers saving at once lost 61 of 200 changes, and
35 reads met an empty plan. Each writer here is its own process, as a team
lead's queue and its sessions' claims are.
"""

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
    # Guards: the 20 November lost changes, writers at once overwriting a plan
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


if __name__ == "__main__":
    unittest.main()
