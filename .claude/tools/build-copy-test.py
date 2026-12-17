#!/usr/bin/env python3
"""Checks Codex's copy of my code: no secret reaches it, and its build never overwrites my newer code."""
# Reason: data lost. Guards: a build brought in over a file another session changed since the copy was made.

import importlib.util
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO

spec = importlib.util.spec_from_file_location("build_copy", os.path.join(os.path.dirname(os.path.abspath(__file__)), "build-copy.py"))
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def put(top: str, files: dict) -> None:
    for rel, text in files.items():
        os.makedirs(os.path.dirname(os.path.join(top, rel)), exist_ok=True)
        with open(os.path.join(top, rel), "w") as f:
            f.write(text)


class BuildCopy(unittest.TestCase):
    def test_a_build_reaches_my_code_only_where_nobody_changed_it_since(self):
        with tempfile.TemporaryDirectory() as top, redirect_stdout(StringIO()):
            root, dst = os.path.join(top, "p"), os.path.join(top, "p-build-05")
            put(root, {"code/a.ts": "a\n", "code/c.ts": "c\n", "code/.env": "k\n", "code/.env.local": "k\n",
                       "code/.env.example": "P=1\n", "node_modules/x.js": "x\n", "package.json": "{}\n", "AGENTS.md": "m\n"})
            build.make(root, dst)
            self.assertEqual(sorted(os.listdir(dst)), [".git", "code", "node_modules", "package.json"])
            self.assertEqual(sorted(os.listdir(os.path.join(dst, "code"))), [".env.example", "a.ts", "c.ts"])
            put(dst, {"code/a.ts": "a2\n", "code/b.ts": "b\n", "package.json": "{1}\n"})
            os.remove(os.path.join(dst, "code/c.ts"))
            put(root, {"code/c.ts": "c, newer\n"})
            with self.assertRaises(SystemExit) as refused:
                build.bring(root, dst, "s-1")
            self.assertIn("code/c.ts", str(refused.exception))
            self.assertFalse(os.path.exists(os.path.join(root, "code/b.ts")))
            put(root, {"code/c.ts": "c\n"})
            build.bring(root, dst, "s-1")
            seen = {r: open(os.path.join(root, r)).read() for r in ("code/a.ts", "code/b.ts", "package.json")}
            self.assertEqual(seen, {"code/a.ts": "a2\n", "code/b.ts": "b\n", "package.json": "{}\n"})
            self.assertFalse(os.path.exists(os.path.join(root, "code/c.ts")))
            with open(os.path.join(root, build.transcripts.WROTE)) as f:
                self.assertEqual([json.loads(n)["file"] for n in f], ["code/a.ts", "code/b.ts", "code/c.ts"])


if __name__ == "__main__":
    unittest.main()
