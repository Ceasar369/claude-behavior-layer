#!/usr/bin/env python3
"""Check hooks/lint-edit.py hands a session its red lines after an edit, and names each red file it is asked."""

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TREE = tempfile.mkdtemp(prefix="lint-edit-test-")
FILE = "code/x/list.ts"
RED = "import unused from './y';\nexport const first = 1;\n"
GREEN = "export const first = 1;\n"
# The stand-in Biome: red, in Biome's words, while the file holds `import unused`.
BIOME = f"""#!{sys.executable}
import sys
text = open(sys.argv[-1]).read()
if "import unused" in text:
    print(sys.argv[-1] + ":1:8 lint/correctness/noUnusedImports  This import is unused.")
    sys.exit(1)
"""


def setUpModule():
    for part in ("hooks", "lib", "pages"):
        shutil.copytree(os.path.join(CLAUDE, part), os.path.join(TREE, ".claude", part),
                        ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
    shutil.copy(os.path.join(CLAUDE, "project.json"), os.path.join(TREE, ".claude", "project.json"))
    biome = os.path.join(TREE, "node_modules", ".bin", "biome")
    os.makedirs(os.path.dirname(biome))
    with open(biome, "w") as f:
        f.write(BIOME)
    os.chmod(biome, os.stat(biome).st_mode | stat.S_IXUSR)
    os.makedirs(os.path.join(TREE, "code", "x"))
    subprocess.run(["git", "init", "-q"], cwd=TREE, check=True)


def tearDownModule():
    shutil.rmtree(TREE, ignore_errors=True)


def put(text: str) -> None:
    with open(os.path.join(TREE, FILE), "w") as f:
        f.write(text)


def edited(rel: str) -> str:
    """What lint-edit.py tells a session after an Edit of REL in the made-up project."""
    event = {"tool_name": "Edit", "tool_input": {"file_path": os.path.join(TREE, rel)},
             "tool_response": {"type": "update"}}
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
    got = subprocess.run([sys.executable, os.path.join(TREE, ".claude", "hooks", "lint-edit.py")],
                         input=json.dumps(event), capture_output=True, text=True, env=env, cwd=TREE, timeout=30)
    return json.loads(got.stdout)["hookSpecificOutput"]["additionalContext"] if got.stdout.strip() else ""


class LintEdit(unittest.TestCase):
    # Guards: AI-21: a file left red sits unseen until another session reads it.
    def test_a_red_edit_is_told_and_a_green_one_is_silent(self):
        put(RED)
        got = edited(FILE)
        self.assertTrue(got.startswith(f"Biome reads `{FILE}` red. Fix it next"), got)
        self.assertIn("noUnusedImports", got)
        put(GREEN)
        self.assertEqual(edited(FILE), "")
        self.assertEqual(edited("notes.md"), "", "only a code file is linted")

    # Guards: a session stopped, or landed its copy, with a red file left for another.
    def test_red_names_each_red_file_in_the_project_or_in_a_copy(self):
        def red(*top: str) -> str:
            return subprocess.run([sys.executable, os.path.join(TREE, ".claude", "hooks", "lint-edit.py"), "red", *top,
                                   FILE, "notes.md"], capture_output=True, text=True, timeout=30).stdout
        put(RED)
        self.assertEqual(red(), FILE + "\n")
        copy = os.path.join(TREE, "copy")
        os.makedirs(os.path.join(copy, "code", "x"))
        shutil.copy(os.path.join(TREE, FILE), os.path.join(copy, FILE))
        put(GREEN)
        self.assertEqual((red(), red("--top", copy)), ("", FILE + "\n"))


if __name__ == "__main__":
    unittest.main()
