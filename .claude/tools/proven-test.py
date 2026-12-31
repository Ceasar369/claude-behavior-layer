#!/usr/bin/env python3
"""Check when proven.py lets a team lead skip a re-run, on a made-up project."""

import importlib.util
import io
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
    def said(self, runs: list, changed: tuple = (0, "x")) -> tuple:
        return proven.verdict(FILE, "33", runs, LANES, changed=lambda paths: changed)

    # Guards: a lead running again a package's type and style checks its builder had just passed.
    def test_a_packages_check_is_proven_by_any_sessions_newest_green_run(self):
        def said(runs: list, changed: tuple = (0, "")) -> bool:
            return proven.check_verdict("lint", "code/machine/backend", runs, LANES, changed=lambda paths: changed)[0]
        name = proven.page.tool("tests-page").check_name("lint", "code/machine/backend")
        green = run(100, name=name, group="checks", seat="14")
        self.assertTrue(said([green], (99, "x")))
        self.assertFalse(said([green], (101, "code/shared/b.ts")))
        self.assertFalse(said([green, {**green, "at": 200, "kind": "failed"}]))
        self.assertFalse(said([{**green, "name": "another"}]))

    def test_only_the_newest_green_run_with_nothing_changed_since_proves_a_file(self):
        self.assertEqual(self.said([run(100)], (99, "x"))[0], True)
        # A change by anyone after the run began makes it stale.
        ok, why = self.said([run(100)], (101, "code/shared/b.ts"))
        self.assertFalse(ok)
        self.assertIn("code/shared/b.ts changed at", why)
        # Only the newest run counts, and a red or narrowed one never proves.
        self.assertFalse(self.said([run(100), run(200, "failed")])[0])
        self.assertTrue(self.said([run(100, "failed"), run(200)])[0])
        self.assertIn("some of its tests alone", self.said([run(100, narrowed=True)])[1])
        # A wildcard run holds its files.
        self.assertTrue(self.said([run(100, ran=["code/machine/backend/src/*.test.ts"])])[0])
        self.assertFalse(self.said([run(100, ran=["code/machine/backend/src/!(a).test.ts"])])[0])
        self.assertIn("session 33 has no run of it", self.said([])[1])
        # A file no lane names is never proven; a file reads its own lane.
        ok, why = proven.verdict("code/other/x.test.ts", "33", [run(100, ran=["code/other/x.test.ts"])], LANES)
        self.assertEqual((ok, why), (False, "no lane names it"))
        self.assertEqual(proven.reads(FILE, LANES), ["code/machine/", "code/shared/"])
        self.assertEqual(proven.reads("code/checks/t.test.ts", LANES), ["code/checks/"])
        # The newest change is read from disk, whoever made it.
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

    # Guards: a test of my own tools rerun green on unchanged tools, as no tool-tests.py run was ever read.
    def test_a_tool_tests_green_run_proves_it_until_its_three_folders_change(self):
        tab = proven.page.tool("tests-page")
        folder = tempfile.mkdtemp(prefix="proven-test-")
        self.addCleanup(shutil.rmtree, folder, True)
        tools, limit = os.path.join(folder, "tools.log"), os.path.join(folder, "log")
        with open(tools, "w") as f:
            f.write("100 · green · .claude/tools/x-test.py · 4s · claude  · pid 7\n"
                    "200 · red · .claude/tools/y-test.py · 4s · claude  · pid 8\n")
        open(limit, "w").close()
        with patch.object(tab, "TOOL_LOG", tools), patch.object(tab, "LIMIT_LOG", limit):
            runs = proven.kept_runs()
        self.assertEqual([(t["ran"], t["kind"]) for t in runs],
                         [([".claude/tools/x-test.py"], "passed"), ([".claude/tools/y-test.py"], "failed")])
        self.assertEqual(proven.reads(".claude/tools/x-test.py", LANES), list(proven.TOOLS))
        said = lambda path, changed: proven.verdict(path, "", runs, LANES, changed=lambda paths: changed)
        self.assertEqual(said(".claude/tools/x-test.py", (99, "x")),
                         (True, f"green at {tab.clock(100)}, and nothing it reads changed since"))
        self.assertIn(".claude/lib/page.py changed at", said(".claude/tools/x-test.py", (101, ".claude/lib/page.py"))[1])
        self.assertIn("was red", said(".claude/tools/y-test.py", (0, ""))[1])
        self.assertEqual(said(".claude/tools/z-test.py", (0, "")), (False, "no session has run it"))
        # A copy outside git finds nothing it reads: never proven.
        self.assertEqual(said(".claude/tools/x-test.py", (0, "")), (False, "none of what it reads is found on disk"))

    # Guards: one session rerunning another's green files, seconds after they passed.
    def test_green_asks_every_sessions_runs_and_names_whose_run_proves_it(self):
        ok, why = proven.verdict(FILE, "", [run(100, seat="21")], LANES, changed=lambda paths: (99, "x"))
        self.assertTrue(ok)
        self.assertIn(", by session 21, and nothing", why)
        judged = proven.verdict
        with patch.object(proven, "kept_runs", return_value=[run(100, seat="21")]), \
                patch.object(proven, "lanes", return_value=LANES), \
                patch.object(proven, "verdict", lambda *a: judged(*a, changed=lambda paths: (99, "x"))), \
                patch("sys.stdout", new_callable=io.StringIO) as out:
            self.assertEqual(proven.main(["green", FILE, "code/checks/t.test.ts"]), 0)
        self.assertEqual(out.getvalue().splitlines()[1:], ["run it · code/checks/t.test.ts · no session has run it",
                                                           "1 of 2 proven."])
        self.assertTrue(out.getvalue().startswith(f"proven · {FILE} · green at "))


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

    # Guards: a package no lane names, the almanac, never proven however long it stayed green.
    def test_a_package_no_lane_names_reads_its_folder_and_what_every_lane_shares(self):
        self.write("code/book/package.json", "{}")
        held = [{"name": "a", "folders": ["a"], "runs": ["code/a/", "package.json", "biome.json"]},
                {"name": "b", "folders": ["b"], "runs": ["code/b/", "package.json"]}]
        self.assertEqual(proven.reads("code/book/test/x.test.ts", held), ["code/book/", "package.json"])
        self.assertEqual(proven.reads("code/nowhere/x.test.ts", held), [])

    # Guards: a flow test left proven once a product file its chart cites had moved.
    def test_a_test_no_lane_names_reading_from_the_root_reads_all_of_code(self):
        flows, alone = "code/book/test/flows.test.ts", "code/book/test/alone.test.ts"
        self.write("code/book/package.json", "{}")
        # The root is named past a file starting a program, two imports away.
        self.write(flows, 'import { cited } from "../tools/cited.ts";\nspawnSync("git");\n')
        self.write("code/book/tools/cited.ts", 'import { ROOT } from "./root.ts";\nreadFileSync(join(ROOT, path));\n')
        self.write("code/book/tools/root.ts", 'export const ROOT = new URL("../../../", import.meta.url);\n')
        self.write(alone, 'readFileSync(join(HERE, name));\n')
        for folder, _, _ in os.walk(os.path.join(self.root, "code")):
            os.utime(folder, (100, 100))
        held = [{"name": "machine", "folders": ["machine/frontend"], "runs": ["code/machine/"]}]
        said = lambda path: proven.verdict(path, "33", [run(500, ran=[path])], held)
        self.assertEqual((said(flows)[0], said(alone)[0]), (True, True))
        self.write("code/machine/frontend/src/neighbour.ts", "export const x = 2;\n", at=900)
        ok, why = said(flows)
        self.assertFalse(ok, why)
        self.assertIn("code/machine/frontend/src/neighbour.ts changed at", why)
        self.assertTrue(said(alone)[0])

    # Guards: a neighbour's edit staling a proven file, or an edit of what it reads leaving it proven.
    def test_only_an_edit_of_what_it_reads_makes_it_stale(self):
        self.write("code/machine/frontend/src/neighbour.ts", "export const x = 2;\n", at=900)
        self.assertEqual(self.said()[0], True)
        self.write("code/machine/frontend/src/d.ts", "export const x = 2;\n", at=900)
        ok, why = self.said()
        self.assertFalse(ok)
        self.assertIn("code/machine/frontend/src/d.ts changed at", why)
        # A lane's own file always counts.
        self.write("code/machine/frontend/src/d.ts", "export const x = 2;\n")
        self.write("package.json", "{}", at=900)
        self.assertIn("package.json changed at", self.said()[1])

    def test_a_file_reads_what_it_imports_or_names_by_address_else_its_whole_lane(self):
        files, folders, why = proven.own(TEST)
        self.assertEqual(files, ["code/machine/frontend/package.json", "code/machine/frontend/src/a.test.ts",
                                 "code/machine/frontend/src/a.ts", "code/machine/frontend/src/c.ts",
                                 "code/machine/frontend/src/d.ts", "code/machine/shared/b.ts"])
        self.assertEqual((folders, why), ([], ""))
        # A file and a folder named by address are read.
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
        self.write("code/machine/frontend/pages/one.md", "y")
        # A file read by a path it never names takes its whole lane.
        self.write("code/machine/frontend/src/c.ts", 'const text = readFileSync(join(HERE, name), "utf8");\n')
        self.assertEqual(proven.own(TEST)[2], "code/machine/frontend/src/c.ts reads a path it never names")
        self.write("code/machine/frontend/src/neighbour.ts", "export const x = 2;\n", at=900)
        ok, why = self.said()
        self.assertFalse(ok)
        self.assertIn("its whole lane counts: code/machine/frontend/src/c.ts reads a path it never names", why)
        # So does a started program, a lost import, and a runner.
        self.write("code/machine/frontend/src/c.ts", 'spawnSync("node", ["x.ts"]);\nconst found = /a/.exec(text);\n')
        self.assertEqual(proven.own(TEST)[2], "code/machine/frontend/src/c.ts starts a program")
        self.write("code/machine/frontend/src/c.ts", 'const found = /a/.exec(text);\nimport "./gone.ts";\n')
        self.assertEqual(proven.own(TEST)[2], "code/machine/frontend/src/c.ts imports ./gone.ts, which is not there")
        self.write("code/machine/frontend/src/c.ts", "export const x = 1;\n")
        self.write("code/machine/frontend/src/run/test.ts", 'spawn("node", ["--test"]);\n')
        self.assertEqual(proven.own(TEST)[2], "code/machine/frontend/src/run/test.ts starts a program")

    def test_a_guard_list_names_each_packages_files_once_and_each_is_on_disk(self):
        with patch.object(proven.project, "GUARDS", {
                "code/machine/backend": {"run": "node r.ts", "files": ["a.test.ts", "b.test.ts"]},
                "code/console/frontend": {"run": "node s.ts", "files": ["c.test.ts"]}}):
            self.assertEqual(proven.guards(["code/machine/vendors/x.ts"]),
                             ["cd code/machine/backend && node r.ts a.test.ts b.test.ts"])
            self.assertEqual(len(proven.guards([])), 2)
            self.assertEqual(proven.guards(["code/checks/x.ts"]), [])
        # This project's own list, as project.json holds it: every guard file it names is on disk.
        root = os.path.dirname(os.path.dirname(HERE))
        if os.path.isdir(os.path.join(root, "code")):
            for folder, held in proven.project.GUARDS.items():
                for f in held["files"]:
                    self.assertTrue(os.path.isfile(os.path.join(root, folder, f)), f"{folder}/{f}")


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=1)
