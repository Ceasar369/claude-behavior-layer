#!/usr/bin/env python3
"""Check hooks/almanac-publish.py publishes only after a commit holding an almanac file, and says its line."""

import importlib.util
import json
import os
import shutil
import tempfile
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location("almanac_publish", os.path.join(HERE, "almanac-publish.py"))
HOOK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HOOK)


def runner(code: int, out: str, calls: list):
    """A stand-in for the publish: it keeps each call, and answers as told."""
    def run(command, **how):
        calls.append(command)
        return types.SimpleNamespace(returncode=code, stdout=out, stderr="")
    return run


def ship(*paths: str) -> dict:
    return {"hook_event_name": "AfterShip", "commit": "abc1234", "paths": list(paths)}


class AlmanacPublish(unittest.TestCase):
    def setUp(self):
        """A project of its own, its almanac's test script as the package names it."""
        root = tempfile.mkdtemp(prefix="almanac-publish-")
        self.addCleanup(shutil.rmtree, root)
        os.makedirs(os.path.join(root, HOOK.FOLDER))
        with open(os.path.join(root, HOOK.FOLDER, "package.json"), "w") as f:
            json.dump({"scripts": {"test": HOOK.LIMITED + "--test test/flows.test.ts"}}, f)
        self.addCleanup(setattr, HOOK, "ROOT", HOOK.ROOT)
        HOOK.ROOT = root

    def test_a_commit_with_no_almanac_file_runs_nothing(self):
        calls = []
        self.assertEqual(HOOK.said(ship("code/checks/deploy.ts", "knowledge/MOC.md"), runner(0, "", calls)), "")
        self.assertEqual(calls, [])

    def test_a_commit_with_an_almanac_file_publishes_and_names_the_commit(self):
        calls = []
        out = "flows.json: 171 flows.\nPublished 204d631b onto almanac, from work at 3a553eb5.\n"
        self.assertEqual(
            HOOK.said(ship("code/almanac/walks/2-sign-up-and-get-in.ts"), runner(0, out, calls)),
            "The almanac is published: Published 204d631b onto almanac, from work at 3a553eb5.")
        self.assertEqual(calls[-1], HOOK.PUBLISH)
        # Its own tests run first, kept, waiting on nothing.
        self.assertEqual(calls[0][:2], ["sh", "-c"])
        self.assertIn(HOOK.KEPT, calls[0][2])

    # Guards: a stale almanac turning a code push red, or hiding its own red.
    def test_a_red_almanac_test_still_publishes_and_reads_red_on_its_own_road(self):
        def run(command, **how):
            if command[:2] == ["sh", "-c"]:
                return types.SimpleNamespace(returncode=1, stdout="# tests 180\n# fail 3\n", stderr="")
            return types.SimpleNamespace(returncode=0, stdout="Published 204d631b onto almanac, from work at 3a.\n",
                                         stderr="")
        self.assertEqual(HOOK.said(ship("code/almanac/walks/2.ts"), run),
                         "The almanac is published, but its tests read red: 3 of 180 tests failed. "
                         "Published 204d631b onto almanac, from work at 3a.")
        # The quiet reporter's total line, code/checks/test-report.ts's, counts alike.
        printed = "test/flows.test.ts · 177 pass · 3 fail · 4.1s\ntotal · 180 tests · 177 pass · 3 fail · 4.2s\n"

        def quiet(command, **how):
            return types.SimpleNamespace(returncode=1, stdout=printed, stderr="") \
                if command[:2] == ["sh", "-c"] else run(command, **how)
        self.assertIn("3 of 180 tests failed.", HOOK.said(ship("code/almanac/walks/2.ts"), quiet))

    # Guards: a red naming no file has no owner, so the shipping session takes a break it never made.
    def test_each_red_test_names_the_project_files_its_failure_names(self):
        for path in ("code/almanac/flows/S7/125-send.ts", "code/web-console/sent.tsx"):
            os.makedirs(os.path.dirname(os.path.join(HOOK.ROOT, path)), exist_ok=True)
            open(os.path.join(HOOK.ROOT, path), "w").close()
        out = ("ok 1 - S7/124-start.ts fits the format.\n"
               "not ok 2 - S7/125-send.ts holds its title.\n"
               "  location: '/home-folder/code/almanac/test/flows.test.ts:66:3'\n"
               "    + 'S7/125-send.ts: box V: code/web-console/sent.tsx has no line 53'\n"
               "# Subtest: S7/126-stop.ts\nok 3 - S7/126-stop.ts fits the format.\n# tests 3\n# fail 1\n")

        def run(command, **how):
            if command[:2] == ["sh", "-c"]:
                return types.SimpleNamespace(returncode=1, stdout=out, stderr="")
            return types.SimpleNamespace(returncode=0, stdout="Published 204d631b onto almanac.\n", stderr="")
        said = HOOK.said(ship("code/almanac/walks/2.ts"), run)
        print(said)
        self.assertEqual(said.splitlines()[1:], [
            "red · S7/125-send.ts holds its title.",
            "file · code/almanac/flows/S7/125-send.ts",
            "file · code/web-console/sent.tsx"])

    # Guards: 22 December, 56 alarms on drawings out of date typed to builders told to leave them.
    def test_a_drawing_out_of_date_is_counted_and_named_to_no_builder(self):
        flow = os.path.join(HOOK.ROOT, "code/almanac/flows/S7/125-send.ts")
        os.makedirs(os.path.dirname(flow))
        open(flow, "w").close()
        out = ("not ok 1 - S7/125-send.ts fits the format, and each cited file and name exists.\n"
               "    + 'S7/125-send.ts: box V: code/web-console/sent.tsx has no name sent'\n# tests 3\n# fail 1\n")

        def run(command, **how):
            red = command[:2] == ["sh", "-c"]
            return types.SimpleNamespace(returncode=int(red), stdout=out if red else "Published 204d631b onto almanac.\n", stderr="")
        self.assertEqual(HOOK.said(ship("code/almanac/walks/2.ts"), run),
                         "The almanac is published, but its tests read red: 1 of 3 tests failed. "
                         "Published 204d631b onto almanac.")

    def test_a_refused_publish_says_its_refusal(self):
        out = "Refused: the branch is protected.\nELIFECYCLE Command failed.\n"
        self.assertEqual(
            HOOK.said(ship("code/almanac/tools/share.ts"), runner(1, out, [])),
            "The almanac was not published: Refused: the branch is protected.")

    def test_any_other_event_runs_nothing(self):
        calls = []
        self.assertEqual(HOOK.said({"hook_event_name": "Stop", "paths": ["code/almanac/x.ts"]}, runner(0, "", calls)), "")
        self.assertEqual(calls, [])


if __name__ == "__main__":
    unittest.main()
