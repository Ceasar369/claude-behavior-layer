#!/usr/bin/env python3
"""Check hooks/behaviour-publish.py publishes .claude/ and knowledge/ alone onto the behaviour branch."""

import importlib.util
import os
import shutil
import subprocess
import tempfile
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = importlib.util.spec_from_file_location("behaviour_publish", os.path.join(HERE, "behaviour-publish.py"))
HOOK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HOOK)


def git(where: str, *args: str) -> str:
    r = subprocess.run(["git", "-C", where, *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise AssertionError(r.stderr)
    return r.stdout.strip()


def write(root: str, path: str, text: str) -> None:
    os.makedirs(os.path.dirname(os.path.join(root, path)), exist_ok=True)
    with open(os.path.join(root, path), "w") as f:
        f.write(text)


def ship(*paths: str) -> dict:
    return {"hook_event_name": "AfterShip", "commit": "abc1234", "paths": list(paths)}


class BehaviourPublish(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="behaviour-publish-")
        self.origin, self.root = os.path.join(self.tmp, "origin.git"), os.path.join(self.tmp, "work")
        git(self.tmp, "init", "-q", "--bare", self.origin)
        git(self.tmp, "init", "-q", "-b", "work", self.root)
        git(self.root, "config", "user.email", "test@example.com")
        git(self.root, "config", "user.name", "Test")
        git(self.root, "remote", "add", "origin", self.origin)
        for path in (".claude/skills/x/SKILL.md", "knowledge/MOC.md", "code/app.ts", ".github/workflows/checks.yml"):
            write(self.root, path, f"{path}\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "first")
        self.was = HOOK.ROOT, HOOK.roads.STATE
        HOOK.ROOT, HOOK.roads.STATE = self.root, os.path.join(self.tmp, "roads")

    def tearDown(self):
        HOOK.ROOT, HOOK.roads.STATE = self.was
        shutil.rmtree(self.tmp)

    def published(self) -> list:
        return sorted(git(self.origin, "ls-tree", "-r", "--name-only", HOOK.BRANCH).splitlines())

    def save(self, path: str, text: str) -> None:
        write(self.root, path, text)
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", "next")

    # Guards: code or a checks file reaching the behaviour branch, which would then run GitHub's checks.
    def test_a_save_holding_behaviour_publishes_its_two_folders_alone(self):
        line = HOOK.said(ship(".claude/skills/x/SKILL.md"))
        self.assertRegex(line, r"^The behaviour is published: Published [0-9a-f]{8} onto behaviour, from work at ")
        self.assertEqual(self.published(), [".claude/skills/x/SKILL.md", "knowledge/MOC.md"])
        self.assertEqual(HOOK.roads.last("behaviour")["red"], False)

    # Guards: a commit pushed for every save, though nothing it holds changed.
    def test_the_same_tree_twice_publishes_once(self):
        HOOK.said(ship("knowledge/MOC.md"))
        first = git(self.origin, "rev-parse", HOOK.BRANCH)
        self.save("code/app.ts", "changed\n")
        line = HOOK.said(ship("knowledge/MOC.md"))
        self.assertIn("behaviour already holds work at", line)
        self.assertEqual(git(self.origin, "rev-parse", HOOK.BRANCH), first)

    # Guards: a later save's behaviour lost, or a code save spending a publish.
    def test_a_later_save_publishes_over_the_last_and_code_alone_publishes_nothing(self):
        HOOK.said(ship("knowledge/MOC.md"))
        first = git(self.origin, "rev-parse", HOOK.BRANCH)
        self.save("knowledge/new.md", "new\n")
        HOOK.said(ship("knowledge/new.md"))
        self.assertEqual(git(self.origin, "rev-parse", f"{HOOK.BRANCH}^"), first)
        self.assertIn("knowledge/new.md", self.published())
        self.assertEqual(HOOK.said(ship("code/app.ts")), "")

    # Guards: a names slip holding the code, or a refused road read green.
    def test_the_names_check_refuses_the_behaviour_alone_and_a_later_save_tries_again(self):
        write(self.root, HOOK.NAMES, "")
        real = HOOK.run

        def flagged(*args, given=None):
            if args[:2] == ("node", HOOK.NAMES):
                return types.SimpleNamespace(returncode=1, stdout="knowledge/MOC.md:1\n", stderr="")
            return real(*args, given=given)
        line = HOOK.said(ship("knowledge/MOC.md"), flagged)
        self.assertEqual(line, "The behaviour was not published: the names check flagged knowledge/MOC.md:1. "
                               "Name each by role or type.")
        self.assertEqual(git(self.origin, "branch", "--list", HOOK.BRANCH), "")
        self.assertTrue(HOOK.roads.last("behaviour")["red"])
        os.remove(os.path.join(self.root, HOOK.NAMES))
        self.assertRegex(HOOK.said(ship("code/app.ts")), r"^The behaviour is published: Published ")

    # Guards: a publish lost because another landed first on GitHub.
    def test_a_publish_behind_the_branch_fetches_and_lands_over_it(self):
        HOOK.said(ship("knowledge/MOC.md"))
        other = os.path.join(self.tmp, "other")
        git(self.tmp, "clone", "-q", "-b", HOOK.BRANCH, self.origin, other)
        write(other, "knowledge/theirs.md", "theirs\n")
        git(other, "add", "-A")
        git(other, "-c", "user.email=t@example.com", "-c", "user.name=T", "commit", "-q", "-m", "theirs")
        git(other, "push", "-q", "origin", HOOK.BRANCH)
        theirs = git(other, "rev-parse", "HEAD")
        self.save("knowledge/mine.md", "mine\n")
        HOOK.said(ship("knowledge/mine.md"))
        self.assertEqual(git(self.origin, "rev-parse", f"{HOOK.BRANCH}^"), theirs)
        self.assertIn("knowledge/mine.md", self.published())

    def test_any_other_event_runs_nothing(self):
        self.assertEqual(HOOK.said({"hook_event_name": "Stop", "paths": ["knowledge/MOC.md"]}), "")


if __name__ == "__main__":
    unittest.main()
