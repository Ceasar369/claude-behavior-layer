#!/usr/bin/env python3
"""Check when proven.py lets a team lead skip a re-run, on a made-up project.

  proven-test.py
"""

import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lib"))

spec = importlib.util.spec_from_file_location("proven", os.path.join(HERE, "proven.py"))
proven = importlib.util.module_from_spec(spec)
spec.loader.exec_module(proven)

LANES = [{"name": "machine", "folders": ["machine/backend"], "runs": ["code/machine/", "code/shared/"]},
         {"name": "checks", "folders": [], "runs": ["code/checks/"]}]
FILE = "code/machine/backend/src/a.test.ts"


def run(at: int, kind: str = "passed", ran=(FILE,), **more) -> dict:
    return {"at": at, "kind": kind, "ran": list(ran), "narrowed": False, **more}


class Proven(unittest.TestCase):
    def said(self, runs: list, changed: tuple = (0, "")) -> tuple:
        return proven.verdict(FILE, "33", runs, LANES, changed=lambda paths: changed)

    def test_a_green_run_with_nothing_changed_since_proves_a_file(self):
        self.assertEqual(self.said([run(100)], (99, "x"))[0], True)

    def test_a_change_by_anyone_after_the_run_began_makes_it_stale(self):
        ok, why = self.said([run(100)], (101, "code/shared/b.ts"))
        self.assertFalse(ok)
        self.assertIn("code/shared/b.ts changed at", why)

    def test_only_the_newest_run_counts_and_a_red_or_narrowed_one_never_proves(self):
        self.assertFalse(self.said([run(100), run(200, "failed")])[0])
        self.assertTrue(self.said([run(100, "failed"), run(200)])[0])
        self.assertIn("some of its tests alone", self.said([run(100, narrowed=True)])[1])

    def test_a_wildcard_run_holds_its_files(self):
        self.assertTrue(self.said([run(100, ran=["code/machine/backend/src/*.test.ts"])])[0])
        self.assertFalse(self.said([run(100, ran=["code/machine/backend/src/!(a).test.ts"])])[0])
        self.assertIn("session 33 has no run of it", self.said([])[1])

    def test_a_file_no_lane_names_is_never_proven(self):
        ok, why = proven.verdict("code/other/x.test.ts", "33", [run(100, ran=["code/other/x.test.ts"])], LANES)
        self.assertEqual((ok, why), (False, "no lane names it"))

    def test_reads_is_a_files_own_lane(self):
        self.assertEqual(proven.reads(FILE, LANES), ["code/machine/", "code/shared/"])
        self.assertEqual(proven.reads("code/checks/t.test.ts", LANES), ["code/checks/"])

    def test_the_newest_change_is_read_from_disk_whoever_made_it(self):
        root = tempfile.mkdtemp(prefix="proven-test-")
        self.addCleanup(shutil.rmtree, root, True)
        subprocess.run(["git", "init", "-q", root], check=True)
        os.makedirs(os.path.join(root, "code/machine/node_modules"))
        for name, at in (("code/machine/a.ts", 100), ("code/machine/b.ts", 200), ("code/machine/node_modules/c.js", 900),
                         ("code/other/d.ts", 950)):
            os.makedirs(os.path.dirname(os.path.join(root, name)), exist_ok=True)
            with open(os.path.join(root, name), "w") as f:
                f.write("x")
            os.utime(os.path.join(root, name), (at, at))
        with open(os.path.join(root, ".gitignore"), "w") as f:
            f.write("node_modules/\n")
        os.utime(os.path.join(root, "code/machine"), (150, 150))
        with patch.object(proven, "ROOT", root):
            self.assertEqual(proven.newest(["code/machine/"]), (200.0, "code/machine/b.ts"))
            # A file added or deleted shows in its folder's time.
            os.utime(os.path.join(root, "code/machine"), (300, 300))
            self.assertEqual(proven.newest(["code/machine/"]), (300.0, "code/machine"))
            # A file named alone never takes its folder's time.
            self.assertEqual(proven.newest(["code/machine/a.ts"]), (100.0, "code/machine/a.ts"))


TEST = "code/machine/frontend/src/a.test.ts"


class Imports(unittest.TestCase):
    """What a test file reads, on a made-up project on disk."""

    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="proven-test-")
        self.addCleanup(shutil.rmtree, self.root, True)
        subprocess.run(["git", "init", "-q", self.root], check=True)
        patcher = patch.object(proven, "ROOT", self.root)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.write("code/machine/frontend/package.json", "{}")
        self.write(TEST, 'import { a } from "./a.ts";\nimport type { B } from "../../shared/b";\n')
        self.write("code/machine/frontend/src/a.ts", 'export { c } from "./c.ts";\nconst later = () => import("./d.ts");\n')
        for name in ("c.ts", "d.ts", "neighbour.ts"):
            self.write(f"code/machine/frontend/src/{name}", "export const x = 1;\n")
        self.write("code/machine/shared/b.ts", "export type B = 1;\n")

    def write(self, name: str, text: str, at: int = 100):
        path = os.path.join(self.root, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        os.utime(path, (at, at))

    def said(self, lane=("code/machine/", "package.json")) -> tuple:
        return proven.verdict(TEST, "33", [run(500, ran=[TEST])],
                              [{"name": "machine", "folders": ["machine/frontend"], "runs": list(lane)}])

    def test_a_file_reads_what_it_imports_and_its_package(self):
        files, folders, why = proven.own(TEST)
        self.assertEqual(files, ["code/machine/frontend/package.json", "code/machine/frontend/src/a.test.ts",
                                 "code/machine/frontend/src/a.ts", "code/machine/frontend/src/c.ts",
                                 "code/machine/frontend/src/d.ts", "code/machine/shared/b.ts"])
        self.assertEqual((folders, why), ([], ""))

    def test_a_neighbours_edit_of_a_file_it_never_imports_leaves_it_proven(self):
        self.write("code/machine/frontend/src/neighbour.ts", "export const x = 2;\n", at=900)
        self.assertEqual(self.said()[0], True)

    def test_an_edit_of_a_file_it_imports_makes_it_stale(self):
        self.write("code/machine/frontend/src/d.ts", "export const x = 2;\n", at=900)
        ok, why = self.said()
        self.assertFalse(ok)
        self.assertIn("code/machine/frontend/src/d.ts changed at", why)

    def test_a_lanes_own_file_always_counts(self):
        self.write("package.json", "{}", at=900)
        self.assertIn("package.json changed at", self.said()[1])

    def test_a_file_and_a_folder_named_by_address_are_read(self):
        self.write("code/machine/frontend/src/c.ts",
                   'const words = new URL("./words.txt", import.meta.url);\n'
                   'for (const page of readdirSync(new URL("../pages/", import.meta.url))) read(page);\n')
        self.write("code/machine/frontend/src/words.txt", "x")
        self.write("code/machine/frontend/pages/one.md", "x")
        files, folders, why = proven.own(TEST)
        self.assertIn("code/machine/frontend/src/words.txt", files)
        self.assertEqual((folders, why), (["code/machine/frontend/pages/"], ""))
        self.assertEqual(self.said()[0], False)  # the folder itself was made after the run
        os.utime(os.path.join(self.root, "code/machine/frontend/pages"), (100, 100))
        self.assertEqual(self.said()[0], True)
        self.write("code/machine/frontend/pages/one.md", "y", at=900)
        self.assertIn("code/machine/frontend/pages/one.md changed at", self.said()[1])

    def test_a_file_read_by_a_path_it_never_names_takes_its_whole_lane(self):
        self.write("code/machine/frontend/src/c.ts", 'const text = readFileSync(join(HERE, name), "utf8");\n')
        self.assertEqual(proven.own(TEST)[2], "code/machine/frontend/src/c.ts reads a path it never names")
        self.write("code/machine/frontend/src/neighbour.ts", "export const x = 2;\n", at=900)
        ok, why = self.said()
        self.assertFalse(ok)
        self.assertIn("its whole lane counts: code/machine/frontend/src/c.ts reads a path it never names", why)

    def test_a_started_program_a_lost_import_and_a_runner_take_the_whole_lane(self):
        self.write("code/machine/frontend/src/c.ts", 'spawnSync("node", ["x.ts"]);\nconst found = /a/.exec(text);\n')
        self.assertEqual(proven.own(TEST)[2], "code/machine/frontend/src/c.ts starts a program")
        self.write("code/machine/frontend/src/c.ts", 'const found = /a/.exec(text);\nimport "./gone.ts";\n')
        self.assertEqual(proven.own(TEST)[2], "code/machine/frontend/src/c.ts imports ./gone.ts, which is not there")
        self.write("code/machine/frontend/src/c.ts", "export const x = 1;\n")
        self.write("code/machine/frontend/src/run/test.ts", 'spawn("node", ["--test"]);\n')
        self.assertEqual(proven.own(TEST)[2], "code/machine/frontend/src/run/test.ts starts a program")

    def test_a_guard_list_names_each_packages_files_once(self):
        with patch.object(proven.project, "GUARDS", {
                "code/machine/backend": {"run": "node r.ts", "files": ["a.test.ts", "b.test.ts"]},
                "code/console/frontend": {"run": "node s.ts", "files": ["c.test.ts"]}}):
            self.assertEqual(proven.guards(["code/machine/vendors/x.ts"]),
                             ["cd code/machine/backend && node r.ts a.test.ts b.test.ts"])
            self.assertEqual(len(proven.guards([])), 2)
            self.assertEqual(proven.guards(["code/checks/x.ts"]), [])


class Project(unittest.TestCase):
    """This project's own list, as project.json holds it."""

    def test_every_guard_file_named_is_on_disk(self):
        root = os.path.dirname(os.path.dirname(HERE))
        root = root if os.path.isdir(os.path.join(root, "code")) else ""
        if not root or not proven.project.GUARDS:
            self.skipTest("no code here")
        for folder, held in proven.project.GUARDS.items():
            for f in held["files"]:
                self.assertTrue(os.path.isfile(os.path.join(root, folder, f)), f"{folder}/{f}")


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=1)
