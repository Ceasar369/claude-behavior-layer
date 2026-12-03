#!/usr/bin/env python3
"""Check the jury tab's refusals and escaping: a run it does not hold and a
launched run are each refused, on a run of their own, and what a session
wrote is escaped, on lib/trial.py's made-up folder."""

import importlib.util
import json
import os
import re
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("jury_page_test", os.path.join(HERE, "jury-page.py"))
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
import registry  # noqa: E402
import trial  # noqa: E402


class PlanEdits(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.work = work.name
        with open(os.path.join(work.name, "plan.json"), "w") as f:
            json.dump({"run": "r1", "question": "Which port?"}, f)
        self.saves = []
        for p in (patch.object(tool, "named", return_value=work.name),
                  patch.object(tool.jury, "save", side_effect=lambda path, plan: self.saves.append(plan))):
            p.start()
            self.addCleanup(p.stop)

    # Guards: a press naming a run that is gone falling back to another, saving over its plan or launching it.
    def test_no_such_run_is_refused(self):
        self.assertEqual(tool.take("05", {"act": ["launch"], "run": ["r9"]}),
                         "Session 05 has no jury run r9. Nothing was typed.")
        self.assertEqual(self.saves, [])

    # Guards: a launched run's plan, the record of what ran, saved over or launched again.
    def test_launching_a_launched_run_is_refused(self):
        with open(os.path.join(self.work, "results.json"), "w") as f:
            json.dump({"run": "r1", "state": "running"}, f)
        self.assertEqual(tool.take("05", {"act": ["launch"]}), "Jury run r1 was already launched. Nothing was typed.")


DONE = {"state": "done", "launched": "2026-11-01T09:00:00", "done": "2026-11-01T09:20:00", "jurors": {"asked": 3},
        "conclusion": {"lead": "It holds, <b>3 of 3</b>.", "model": "claude-opus-5-5"}, "cost": {"line": "Cost · $1.20"},
        "claims": [{"n": 1, "text": "Port is 1100.", "outcome": "holds", "count": "3 of 3", "why": "Every juror read it.",
                    "rounds": 1, "answers": [{"juror": "A1", "session": "A", "answer": "holds", "why": "It reads 1100.",
                                              "quote": "PORT = 1100", "place": "lib/ports.py:12", "model": "opus"},
                                             {"juror": "A2", "session": "A", "answer": "no answer"}]}]}


class Drawn(unittest.TestCase):
    """What 1100 draws on the contract, from the made-up folder."""

    def setUp(self):
        world = trial.world()
        world.__enter__()
        self.addCleanup(world.__exit__, None, None, None)

    # Guards: words a juror brought from outside running as script on 1100, whose presses type into panes.
    def test_what_a_session_wrote_is_escaped(self):
        run = tool.newest("05")
        with open(os.path.join(run, "plan.json")) as f:
            plan = json.load(f)
        results = os.path.join(run, "results.json")
        registry.write_whole(results, json.dumps({"run": plan["run"], **DONE}))
        got = tool.drawn("05")
        self.assertNotIn("failed to draw", got)
        self.assertNotIn("<b>3 of 3</b>", got)
        os.remove(results)
        registry.write_whole(os.path.join(run, "plan.json"),
                             json.dumps({**plan, "question": "</script><b>out</b>"}, indent=1))
        got = tool.drawn("05")
        data = json.loads(re.search(r'<script type="application/json" id="plan">(.*?)</script>', got, re.S).group(1))
        self.assertEqual(data["question"], "</script><b>out</b>")
        self.assertNotIn("</script><b>out</b>", got)


if __name__ == "__main__":
    unittest.main()
