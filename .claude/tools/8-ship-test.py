#!/usr/bin/env python3
"""Check hooks/8-ship.py refuses a push on a secret, with no scanner or on a red Lint line."""

import importlib.util
import os
import secrets
import shutil
import string
import subprocess
import tempfile
import unittest

CLAUDE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOOK = os.path.join(CLAUDE, "hooks", "8-ship.py")
spec = importlib.util.spec_from_file_location("ship", HOOK)
ship = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ship)

# A stand-in for push-lint.ts, handed the push's base as $1.
RED_LINT = ["sh", "-c", 'echo "$1" > asked; '
                        'echo "green · docs · Lint · 7s"; '
                        'echo "red   · host · Lint · 7s"; '
                        'echo "  Found 1 error."; echo "Lint is red."; exit 1', "sh"]


class Done(Exception):
    pass


class Words(list):
    event = {"session_id": "a-session"}

    def first(self) -> str:
        return self[0] if self else ""


def run(where: str, *args: str) -> str:
    return subprocess.run(["git", "-C", where, *args], capture_output=True, text=True, check=True).stdout


class Ship(unittest.TestCase):
    """A project of its own, its branch tracking a bare remote, one file
    left to ship. The hook's git push is stood in for, and counted."""

    def setUp(self):
        self.top = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.top)
        remote, self.root = os.path.join(self.top, "remote.git"), os.path.join(self.top, "project")
        run(self.top, "init", "--bare", "-q", remote)
        run(self.top, "init", "-q", "-b", ship.BRANCH, self.root)
        run(self.root, "config", "user.name", "Committer 1")
        run(self.root, "config", "user.email", "ship-test@example.invalid")
        # The project's own rules, where this layer sits in one: a fix's copy holds none.
        rules = os.path.join(os.path.dirname(CLAUDE), ".gitleaks.toml")
        if os.path.isfile(rules):
            shutil.copy(rules, self.root)
        self.write("pnpm-workspace.yaml", "packages: []\n")
        run(self.root, "add", "-A")
        run(self.root, "commit", "-q", "-m", "First")
        run(self.root, "remote", "add", "origin", remote)
        run(self.root, "push", "-q", "-u", "origin", ship.BRANCH)

        self.pushed, self.watched = 0, []
        git = ship.git

        def stand_in(*args):
            if args == ("push",):
                self.pushed += 1
                return subprocess.CompletedProcess(args, 0, "", "")
            return git(*args)

        def done(line, end=False):
            raise Done(line)

        def watch(sha, session_id, code):
            self.watched.append((sha, session_id, code))
            return ship.WATCHING

        def prove(sha):
            self.proved.append(sha)
            return "proving"

        self.proved = []
        for name, value in (("git", stand_in), ("after_ship", lambda lines: ""), ("LINT", RED_LINT),
                            ("watch", watch), ("prove", prove)):
            self.addCleanup(setattr, ship, name, getattr(ship, name, None))
            setattr(ship, name, value)
        for name, value in (("ROOT", self.root), ("done", done)):
            self.addCleanup(setattr, ship.hook, name, getattr(ship.hook, name))
            setattr(ship.hook, name, value)

    def write(self, name: str, text: str) -> None:
        with open(os.path.join(self.root, name), "w") as f:
            f.write(text)

    def ship(self, word: str) -> str:
        self.addCleanup(setattr, ship.hook, "words", ship.hook.words)
        ship.hook.words = lambda trigger: Words([word] if word else [])
        with self.assertRaises(Done) as said:
            ship.main()
        return str(said.exception)

    def kept(self) -> int:
        return len(run(self.root, "log", "--oneline", "@{u}..HEAD").splitlines())

    def shipped(self) -> str:
        """SHIPS' last line, as the Tests tab reads it."""
        with open(os.path.join(self.root, ship.SHIPS)) as f:
            return f.read().splitlines()[-1]

    def with_lint(self) -> None:
        """The project holds push-lint.ts, beside a proof file naming its
        no-code folders, as the ship reads them. Both committed and pushed,
        so only the change under test is shipped."""
        os.makedirs(os.path.join(self.root, "code", "checks"))
        self.write(ship.LINT_FILE, "")
        self.write(ship.PROOF_FILE, 'const NOT_CODE = [\n  ".claude/",\n];\n')
        self.write(".gitignore", "asked\n")
        run(self.root, "add", "-A")
        run(self.root, "commit", "-q", "-m", "Lint")
        run(self.root, "push", "-q")

    def asked(self) -> str:
        """The base lint was asked about, or "" when it was not."""
        path = os.path.join(self.root, "asked")
        if not os.path.isfile(path):
            return ""
        with open(path) as f:
            return f.read().strip()

    # Guards: a secret pushed to GitHub.
    def test_push_refused_on_secret(self):
        # Made here, never written in this file, so no scan of it flags it.
        token = "ghp_" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(36))
        self.write("leak.py", f'token = "{token}"\n')
        said = self.ship("push")
        self.assertIn("Nothing was pushed: 1 commit kept on", said)
        self.assertIn("The secret scan flagged:\n- leak.py, line 1: github-pat", said)
        self.assertNotIn(token, said)
        self.assertEqual((self.pushed, self.kept()), (0, 1))
        # Its refusal keeps its reason, for the Tests tab.
        self.assertTrue(self.shipped().endswith(" · the secret scan flagged leak.py"), self.shipped())

    # Guards: code pushed past a red Lint line, the lint's refusal gone.
    def test_a_code_push_on_a_red_lint_line_is_refused(self):
        self.with_lint()
        self.write("a.ts", "export const a = 1;\n")
        said = self.ship("push")
        self.assertEqual(said, "\n".join([
            f"Nothing was pushed: 1 commit kept on {ship.BRANCH}.",
            "red   · host · Lint · 7s", "  Found 1 error.", "Lint is red."]))
        self.assertEqual(self.asked(), "@{u}")
        self.assertEqual((self.pushed, self.kept()), (0, 1))
        self.assertTrue(self.shipped().endswith(" · lint red: host · Lint"), self.shipped())

    # Guards: a session's own red file pushed as if another session's.
    def test_a_red_lint_line_naming_the_pushing_sessions_file_is_refused(self):
        self.with_lint()
        self.write("a.ts", "export const a = 1;\n")
        named = ["sh", "-c", 'echo "red   · host · Lint · 7s"; echo "  file · a.ts"; '
                             'echo "  file · b.ts"; echo "Lint is red."; exit 1', "sh"]
        for name, value in (("LINT", named), ("writers", lambda files, session_id: {"a.ts": "", "b.ts": "21"})):
            self.addCleanup(setattr, ship, name, getattr(ship, name))
            setattr(ship, name, value)
        self.assertIn(f"Nothing was pushed: 1 commit kept on {ship.BRANCH}.", self.ship("push"))
        self.assertEqual((self.pushed, self.kept()), (0, 1))
        self.assertTrue(self.shipped().endswith(" · lint red on a.ts"), self.shipped())
        # The same red, on another session's files alone, lets the push go, and names each.
        ship.writers = lambda files, session_id: {"a.ts": "21"}
        self.write("c.ts", "export const c = 1;\n")
        said = self.ship("push")
        self.assertIn(f"{ship.PASSED}\n- a.ts, session 21's\n- b.ts, no running session's", said)
        self.assertEqual(self.pushed, 1)

    # Guards: a push GitHub fails, or whose real tests fail, seen by nobody once the ship returns.
    def test_a_push_hands_its_commit_to_the_watch_and_the_proof(self):
        self.write("clean.py", "x = 1\n")
        said = self.ship("push")
        self.assertEqual(said, f"1 commit successfully pushed to {ship.BRANCH}.\n{ship.WATCHING}\nproving")
        head = run(self.root, "rev-parse", "HEAD").strip()
        self.assertEqual(self.watched, [(head, "a-session", True)])
        self.assertEqual(self.proved, [head])

    def test_a_push_changing_no_code_starts_no_proof(self):
        self.with_lint()
        os.makedirs(os.path.join(self.root, ".claude"))
        self.write(".claude/note.md", "x\n")
        self.assertNotIn("proving", self.ship("push"))
        self.assertEqual(self.proved, [])

    # Guards: a push going out unscanned for secrets on a Mac with no scanner.
    def test_no_gitleaks_pushes_nothing(self):
        self.addCleanup(setattr, ship.shutil, "which", ship.shutil.which)
        ship.shutil.which = lambda name: None
        self.write("clean.py", "x = 1\n")
        said = self.ship("push")
        self.assertIn("gitleaks is not installed on this Mac. Install it: brew install gitleaks.", said)
        self.assertEqual(self.pushed, 0)


if __name__ == "__main__":
    unittest.main()
