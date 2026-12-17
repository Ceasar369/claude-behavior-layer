#!/usr/bin/env python3
"""Check tools/github-minutes.py counts each job as GitHub bills it, asks for a finished run once, and prices a push by its lanes."""

import datetime
import importlib.util
import os
import shutil
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("github_minutes", os.path.join(HERE, "github-minutes.py"))
minutes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(minutes)

NOW = datetime.datetime(2026, 12, 7, 18, 0, tzinfo=datetime.timezone.utc)
EVERY = ["docs", "host"]


def job(name: str, began: str, ended: str, conclusion: str = "success", attempt: int = 1, steps=("a step",)) -> dict:
    return {"name": name, "started_at": f"2026-12-07T{began}Z", "completed_at": f"2026-12-07T{ended}Z" if ended else None,
            "conclusion": conclusion, "run_attempt": attempt, "steps": list(steps)}


class Minutes(unittest.TestCase):
    def setUp(self):
        top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, top)
        self.asked, self.status = [], "in_progress"
        self.jobs = {
            1: [job("secrets", "10:00:00", "10:00:12"), job("host", "10:01:00", "10:05:01")],
            2: [job("secrets", "17:30:00", "17:30:12"), job("docs, slice 1 of 2", "17:31:00", "17:34:00"),
                job("docs, slice 2 of 2", "17:31:00", "17:35:10"), job("docs", "17:36:00", "17:36:03"),
                job("host", "17:31:00", "17:31:00", "skipped", steps=())],
            3: [job("secrets", "17:50:00", "17:50:30"), job("docs, slice 1 of 2", "17:55:00", "", "")],
        }

        def ask(path):
            self.asked.append(path)
            if "/jobs" in path:
                held = self.jobs[int(path.split("/runs/")[1].split("/")[0])]
                return {"total_count": len(held), "jobs": held}
            return {"total_count": 3, "workflow_runs": [
                {"id": n, "run_attempt": 1, "head_sha": f"sha{n}", "head_branch": minutes.project.BRANCH,
                 "created_at": f"2026-12-07T1{n}:00:00Z", "status": self.status if n == 3 else "completed"}
                for n in (3, 2, 1)]}

        for where, name, value in (
                (minutes, "ask", ask), (minutes, "KEPT", os.path.join(top, "runs.json")),
                (minutes.project, "MINUTES", {"allowance": 3000, "floor": 600, "since": "2026-12-07T17:00:00Z", "pick": []})):
            self.addCleanup(setattr, where, name, getattr(where, name))
            setattr(where, name, value)

    # Guards: minutes counted low, each job's started minute lost, or another account's counted as ours;
    # every push asking GitHub for every run of the month again; a push priced on a red or half-done
    # run, so far under its cost; its line naming the wrong cost or what is left.
    def test_minutes_spent_and_a_push_priced_as_github_bills_them(self):
        # Run 1 came before. Run 2: 1 + 3 + 5 + 1, its skipped job free. Run 3: 1, and 5 still going.
        self.assertEqual(minutes.spent(minutes.runs(NOW), NOW), 16)

        self.asked.clear()
        found = minutes.runs(NOW)
        self.assertEqual([p.split("/runs/")[1].split("/")[0] for p in self.asked if "/jobs" in p], ["3"])
        self.assertEqual([r["sha"] for r in found if r["going"]], ["sha3"])

        self.assertEqual(minutes.cost(found, ["docs"], EVERY), (1 + 9, []))
        self.assertEqual(minutes.cost(found, ["docs", "host"], EVERY), (1 + 9 + 5, []))
        self.assertEqual(minutes.cost(found, ["tokens"], [*EVERY, "tokens"]), (1, ["tokens"]))

        self.assertEqual(minutes.said({"left": 2916, "cost": 145, "unknown": []}),
                         "This push costs about 145 GitHub minutes. GitHub minutes: 2,916 left of 3,000 this month.")


if __name__ == "__main__":
    unittest.main()
