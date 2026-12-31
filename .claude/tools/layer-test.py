#!/usr/bin/env python3
"""Check layer.py: an old copy's update after a rewrite, a settled merge's commit, and two refusals, in a made-up project."""

import importlib.util
import os
import subprocess
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location("layer", os.path.join(HERE, "layer.py"))
LAYER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(LAYER)

WHO = {"GIT_AUTHOR_NAME": "Test", "GIT_AUTHOR_EMAIL": "test@example.invalid",
       "GIT_COMMITTER_NAME": "Test", "GIT_COMMITTER_EMAIL": "test@example.invalid"}


class Finish(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name
        self.env = {k: os.environ.get(k) for k in WHO}
        os.environ.update(WHO)
        self.kept = (LAYER.ROOT, LAYER.check)
        LAYER.ROOT = self.root
        LAYER.check = lambda: "  pass  checked."
        self.git("init", "-q", "-b", "work")
        self.put("shared.md", "one\n")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "start")

    def tearDown(self):
        LAYER.ROOT, LAYER.check = self.kept
        for k, v in self.env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.tmp.cleanup()

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-C", self.root, *args], capture_output=True, text=True).stdout.strip()

    def put(self, name: str, text: str) -> None:
        with open(os.path.join(self.root, name), "w") as f:
            f.write(text)

    def clash(self) -> None:
        """A merge left open on one file changed on both sides."""
        self.git("checkout", "-q", "-b", "public")
        self.put("shared.md", "the layer's\n")
        self.git("commit", "-q", "-am", "layer")
        self.git("checkout", "-q", "work")
        self.put("shared.md", "this project's\n")
        self.git("commit", "-q", "-am", "project")
        self.git("merge", "--no-commit", "--no-ff", "public")

    def test_no_merge_open_is_refused(self):
        with self.assertRaises(LAYER.Refused) as got:
            LAYER.finish()
        self.assertIn("no merge is open", str(got.exception))

    def test_a_file_still_clashing_is_refused(self):
        self.clash()
        with self.assertRaises(LAYER.Refused) as got:
            LAYER.finish()
        self.assertIn("shared.md", str(got.exception))
        self.assertTrue(self.git("rev-parse", "-q", "--verify", "MERGE_HEAD"))

    def test_a_settled_merge_commits_with_its_trailer_then_checks(self):
        self.clash()
        sha = self.git("rev-parse", "--short=8", "MERGE_HEAD")
        self.put("shared.md", "both\n")
        self.git("add", "shared.md")
        said = LAYER.finish()
        message = self.git("log", "-1", "--format=%B")
        self.assertIn(f"Update the layer to {sha}", message)
        self.assertIn(LAYER.project.TRAILER, message)
        self.assertIn("checked.", said)
        self.assertFalse(self.git("rev-parse", "-q", "--verify", "MERGE_HEAD"))

    # Guards: the public history rewritten, two projects' next update clashed on 224 and 225 files.
    def test_an_old_copy_takes_a_rewritten_layer_and_keeps_its_own_lines(self):
        public = os.path.join(self.root, ".git", LAYER.project.LAYER)
        there = lambda *args: subprocess.run(["git", "-C", public, *args], capture_output=True, text=True, check=True)
        self.put("theirs.md", "one\n")
        self.git("add", ".")
        self.git("commit", "-q", "-m", "the layer, taken")
        subprocess.run(["git", "clone", "-q", "-b", "work", self.root, public], check=True, capture_output=True)
        there("branch", "-m", "main")
        self.git("remote", "add", LAYER.REMOTE, public)
        self.git("fetch", "-q", LAYER.REMOTE, "main")
        self.put("shared.md", "this project's\n")
        self.git("commit", "-q", "-am", "project")
        there("checkout", "-q", "--orphan", "fresh")
        with open(os.path.join(public, "theirs.md"), "w") as f:
            f.write("two\n")
        there("commit", "-q", "-am", "one commit")
        there("branch", "-M", "main")
        self.assertIn("Updated", LAYER.update())
        for name, text in (("shared.md", "this project's\n"), ("theirs.md", "two\n")):
            with open(os.path.join(self.root, name)) as f:
                self.assertEqual(f.read(), text)
        self.assertEqual(self.git("replace", "-l"), "")
        self.assertIn("Up to date", LAYER.update())


if __name__ == "__main__":
    unittest.main()
