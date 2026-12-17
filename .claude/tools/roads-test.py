#!/usr/bin/env python3
"""Check lib/roads.py reads each road's colour, lacking saves and line, on a real repository in /tmp."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))
import project  # noqa: E402
import roads  # noqa: E402


def git(where: str, *args: str) -> str:
    return subprocess.run(["git", "-C", where, *args], capture_output=True, text=True, check=True).stdout.strip()


class Stand(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="roads-")
        git(self.tmp, "init", "-q", "-b", project.BRANCH)
        git(self.tmp, "config", "user.email", "test@example.com")
        git(self.tmp, "config", "user.name", "Test")
        self.was = roads.registry.ROOT, roads.STATE, roads.DEPLOYS
        roads.registry.ROOT = self.tmp
        roads.STATE, roads.DEPLOYS = os.path.join(self.tmp, "roads"), os.path.join(self.tmp, "deploy")

    def tearDown(self):
        roads.registry.ROOT, roads.STATE, roads.DEPLOYS = self.was
        shutil.rmtree(self.tmp)

    def save(self, path: str) -> str:
        os.makedirs(os.path.dirname(os.path.join(self.tmp, path)), exist_ok=True)
        with open(os.path.join(self.tmp, path), "a") as f:
            f.write("x\n")
        git(self.tmp, "add", "-A")
        git(self.tmp, "commit", "-q", "-m", path)
        return git(self.tmp, "rev-parse", "HEAD")

    def by_road(self) -> dict:
        """Each road as the rail reads it, once the ship counted."""
        roads.counted()
        return {r["road"]: r for r in roads.stand()}

    # Guards: a draw of 1100 starting git, which its gate refuses.
    def test_the_rail_reads_counts_kept_and_starts_no_program(self):
        roads.kept("behaviour", self.save("knowledge/MOC.md"), False, "x")
        roads.counted()
        real, roads.subprocess.run = roads.subprocess.run, None
        try:
            self.assertEqual(roads.stand()[0]["lacks"], 0)
        finally:
            roads.subprocess.run = real

    # Guards: a road read current while saves wait behind it, or a refusal read green.
    def test_each_road_counts_only_the_saves_it_lacks(self):
        first = self.save("knowledge/MOC.md")
        roads.kept("behaviour", first, False, "The behaviour is published: Published 1 onto behaviour.")
        os.makedirs(os.path.join(roads.DEPLOYS, "2026-12-09-1805"))
        with open(os.path.join(roads.DEPLOYS, "2026-12-09-1805", "after.json"), "w") as f:
            json.dump({"commit": first}, f)
        self.save("code/app.ts")
        self.save("code/app.ts")
        got = self.by_road()
        self.assertEqual((got["behaviour"]["colour"], got["behaviour"]["lacks"]), ("green", 0))
        self.assertRegex(got["behaviour"]["line"], r"^Behaviour: published at \d\d:\d\d, from \w{8}\. No save behind\.$")
        self.assertEqual((got["almanac"]["colour"], got["almanac"]["line"]), ("red", "Almanac: never published yet."))
        self.assertEqual((got["server"]["colour"], got["server"]["lacks"]), ("red", 2))
        self.assertRegex(got["server"]["line"], rf"^Server: runs {first[:8]}, deployed at \d\d:\d\d\. 2 saves behind\.$")
        roads.kept("behaviour", first, True, "The behaviour was not published: the names check flagged x:1.")
        self.save("knowledge/MOC.md")
        got = self.by_road()["behaviour"]
        self.assertEqual((got["colour"], got["lacks"]), ("red", 1))
        self.assertRegex(got["line"], r"^Behaviour: red at \d\d:\d\d\. the names check flagged x:1\. 1 save behind\.$")
        # Guards: my co-founder's answers waited on GitHub, and nothing on 1100 said so.
        roads.kept("almanac", first, False, "The almanac is published: Published 1 onto almanac.")
        self.assertEqual(self.by_road()["almanac"]["colour"], "green")
        roads.keep_answers(2)
        got = self.by_road()["almanac"]
        self.assertEqual(got["colour"], "red")
        self.assertTrue(got["line"].endswith("2 answers of my co-founder's wait, not yet folded."), got["line"])
        # A flow holding a stale box turns it red too.
        roads.keep_answers(0)
        with open(roads.stale_file(), "w") as f:
            json.dump({"stale": 1}, f)
        got = self.by_road()["almanac"]
        self.assertEqual(got["colour"], "red")
        self.assertTrue(got["line"].endswith("1 flow cite stale code, changed since checked."), got["line"])
        self.assertIn(roads.stale_file(), roads.heard())

    # Guards: mission BA deletes moved.ts, and a count from it froze 1100's Almanac line.
    def test_stale_flows_counts_each_flow_once_leaving_out_walks_and_the_stack(self):
        printed = ("a.ts#one · its code changed\n"
                   "  145 · chart/A · words\n"
                   "  145 · chart/B · words\n"
                   "  walk-3 · 1.2 · words\n"
                   "b.ts#two · never read\n"
                   "  150 · box · words\n"
                   "  stack · tool/x · words\n")
        self.assertEqual(roads.stale_flows(printed), 2)
        self.assertEqual(roads.stale_flows(""), 0)

    # Guards: a flow drawn, never checked, and counted nowhere.
    def test_a_count_keeps_the_flows_drawn_but_never_checked(self):
        printed = ("a.ts#one · its code changed\n"
                   "  145 · chart/A · words\n"
                   "2 drawn, never checked: 41, 167\n")
        self.addCleanup(setattr, roads.subprocess, "run", roads.subprocess.run)
        roads.subprocess.run = lambda *a, **k: subprocess.CompletedProcess(a, 0, printed, "")
        roads.recount()
        self.assertEqual((roads.stale(), roads.stale("never")), (1, 2))

    # Guards: a night run's red read nowhere, a deploy going out over it.
    def test_a_red_night_run_turns_the_server_line_red_with_its_file_and_test(self):
        first = self.save("code/app.ts")
        os.makedirs(os.path.join(roads.DEPLOYS, "2026-12-10-1330"))
        with open(os.path.join(roads.DEPLOYS, "2026-12-10-1330", "after.json"), "w") as f:
            json.dump({"commit": first}, f)
        self.assertEqual(roads.night_line(), "Night run: not read yet.")
        roads.keep_night({"state": "red", "commit": first, "said": "code/app.test.ts · it adds"})
        got = self.by_road()["server"]
        self.assertEqual(got["colour"], "red")
        self.assertTrue(got["line"].endswith(
            "Night run: red: code/app.test.ts · it adds. Deploys pause until a fix reads green."), got["line"])
        roads.keep_night({"state": "green", "commit": first, "said": "fixed by 1a2b3c4d"})
        self.assertEqual(self.by_road()["server"]["colour"], "green")
        self.assertEqual(roads.night_line(), "Night run: green, fixed by 1a2b3c4d.")
        self.assertIn(roads.night_file(), roads.heard())

    # Guards: GitHub starting no night run, and the line still saying an older night's word.
    def test_a_night_github_never_started_is_said_past_four_and_a_red_stays_red(self):
        old = {"state": "skipped", "at": "2026-12-10 19:57:39"}
        at_three, at_eight = (2026, 12, 12, 3, 30, 0, 5, 346, -1), (2026, 12, 12, 8, 0, 0, 5, 346, -1)
        self.assertEqual(roads.night_line(old, at_three), "Night run: skipped, no code changed.")
        self.assertEqual(roads.night_line(old, at_eight), "Night run: none read since 2026-12-10.")
        self.assertIn("red: a", roads.night_line({**old, "state": "red", "said": "a"}, at_eight))
        self.assertEqual(roads.night_line({**old, "at": "2026-12-12 03:30:00"}, at_eight),
                         "Night run: skipped, no code changed.")


if __name__ == "__main__":
    unittest.main()
