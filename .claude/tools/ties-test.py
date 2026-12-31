#!/usr/bin/env python3
"""Reason: a reused number grouped a dead session's launches under its successor. Check a launch tie follows its session, never a reused number, and that only lib/ties.py reads one."""

import json
import os
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(CLAUDE, "lib"))
import follow  # noqa: E402
import registry  # noqa: E402
import ties  # noqa: E402
import transcripts  # noqa: E402

# Any read of a "by" key. Records once kept their launcher's number there,
# and nine files read it straight. Each file below reads a "by" that is no
# record's launcher, so many times: a new read anywhere fails, until its
# writer reads a launch through ties.launcher(), or lists what its "by" is.
BY = re.compile(r"""\.get\(["']by["']|\[["']by["']\]""")
OTHER_BY = {
    "lib/drive.py": 1,           # a drive's driver, read through drive.driver()
    "lib/follow.py": 1,          # a session id
    "lib/grouping.py": 1,        # the company that drew a variation
    "lib/handover.py": 3,        # a handover press's driver
    "lib/night.py": 3,           # a typed line's typist
    "lib/prototype_check.py": 1,  # the company that drew a variation
    "lib/typist.py": 3,          # a typed line's typist
    "tools/app-door.py": 6,      # a wave opinion's author, or the app chat
    "tools/clarify-page.py": 22,  # a wave opinion's author
    "tools/decisions-page.py": 1,  # a wave opinion's author
    "tools/drive.py": 1,         # a chain moving its leads' driver to a new seat
    "tools/prototype-page.py": 1,  # the company that drew a variation
    "tools/tests-page.py": 8,    # a test run's starting session
    "tools/workstation.py": 2,   # a driven session's driver
}


class Launcher(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        p = patch.object(registry, "folder", side_effect=lambda n: os.path.join(work.name, n))
        p.start()
        self.addCleanup(p.stop)
        self.held = {"01": {"number": "01", "session_id": "old-01"},
                     "04": {"number": "04", "session_id": "sid-04"}}
        self.held["04"].update(ties.tie("01", self.held))

    def test_the_launching_session_holds_its_launch(self):
        self.assertEqual(ties.launcher("04", self.held), "01")

    def test_a_new_session_on_the_number_holds_none(self):
        self.held["01"] = {"number": "01", "session_id": "new-01"}
        self.assertEqual(ties.launcher("04", self.held), "")

    def test_a_launcher_that_moved_numbers_keeps_its_launch(self):
        self.held["12"] = {**self.held.pop("01"), "number": "12"}
        self.assertEqual(ties.launcher("04", self.held), "12")

    def test_a_handover_successor_keeps_its_launch(self):
        self.held["01"] = {"number": "01", "session_id": "successor-01"}
        with patch.object(follow, "copied", return_value={"old-01"}):
            self.assertEqual(ties.launcher("04", self.held), "01")

    # Bug: every session its driver launched read as working with me, so no ask of a build woke its driver.
    def test_only_a_launch_to_work_with_me_says_so(self):
        for said, work, purpose, mine in (
                ("Think my mission recipes through with me, then write them.", "", "", True),
                ("Prototype a third colour, through /4-prototype, then build the look I lock.", "", "", True),
                ("Run /thinker-almanac first. Done when: I agree your wave.", "", "", True),
                ("Read the brief.", "Thinking with me", "", True), ("Read the brief.", "", "me", True),
                ("Build two fixes to my behaviour, agreed with me on a wave. Run /5-coder first.", "", "", False),
                ("I want the draft editable, as session 72 ruled it with me last night.", "", "", False),
                ("Read your mission file whole, then do what it says.", "Almanac flows", "", False),
                ("Prototype the Help page, through /4-prototype.", "", "test", False)):
            self.assertEqual(ties.for_me(said, work, purpose), mine, said)
        # A successor whose tie predates this reads its seat's first conversation, never its own first line.
        with tempfile.TemporaryDirectory() as tmp:
            first, own = os.path.join(tmp, "first.jsonl"), os.path.join(tmp, "own.jsonl")
            for path, said in ((first, "Think my themes through with me."),
                               (own, "First, run the skill `0-session` with exactly `04 keep`. It gives you its seat.")):
                with open(path, "w") as f:
                    f.write(json.dumps({"type": "user", "message": {"role": "user", "content": said}}) + "\n")
            del self.held["04"][ties.KEY]["with_me"]
            self.held["04"]["transcript"] = own
            with patch.object(transcripts, "handed", return_value=[first]):
                self.assertTrue(ties.with_me("04", self.held))

    def test_a_record_with_no_tie_has_no_launcher(self):
        self.assertEqual(ties.launcher("01", self.held), "")


class OnlyTiesReadsATie(unittest.TestCase):
    def test_no_other_file_reads_a_launch_tie(self):
        found, reads = [], {}
        for part in ("lib", "tools", "hooks"):
            for root, _, names in os.walk(os.path.join(CLAUDE, part)):
                for name in names:
                    path = os.path.join(root, name)
                    if not name.endswith(".py") or name.endswith("-test.py") or path.endswith(os.path.join("lib", "ties.py")):
                        continue
                    rel = os.path.relpath(path, CLAUDE)
                    with open(path, encoding="utf-8") as f:
                        for i, line in enumerate(f, 1):
                            if ties.KEY in line or "ties.KEY" in line:
                                found.append(f"{rel}:{i}: {line.strip()}")
                            if n := len(BY.findall(line)):
                                reads[rel] = reads.get(rel, 0) + n
        self.assertEqual(found, [], "Read a launch tie through ties.launcher(), never by its number:\n" + "\n".join(found))
        self.assertEqual(reads, OTHER_BY, "A \"by\" read changed. A launch reads through ties.launcher(); any other "
                                          "\"by\" is listed in OTHER_BY, with what it is.")


if __name__ == "__main__":
    unittest.main()
